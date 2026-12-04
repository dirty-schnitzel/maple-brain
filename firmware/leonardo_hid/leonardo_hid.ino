// leonardo_hid - PLAN-second-pc.md, test P2: a prototype, not the final sender.
//
// The Leonardo is a USB keyboard + mouse for the PC its USB plug is in. Commands come in over
// Serial1 (pins 0 / 1, from the USB-to-TTL adapter) or over Serial (its own USB serial port, for
// bench tests); each is answered on the port it came from with the Leonardo's own clock (micros).
//
// Command, 6 bytes:  0xA5  op  a  b  seq  xor(of the 5 before)
// Answer,  8 bytes:  0x5A  seq  status  micros (4, little endian)  xor(of the 7 before)
//   status 0 = done, 1 = queue full, 2 = unknown op, 0xDD = the dead-man fired (unasked, seq 0)
//
//   'D' a = key      key down   (Arduino Keyboard codes: ASCII, 0x80.. modifiers and named keys)
//   'U' a = key      key up
//   'M' a, b = int8  mouse move dx, dy (counts)
//   'B' a = buttons  mouse button down      'b' a = buttons   mouse button up
//   'R'              release everything, drop what is queued
//   'H'              heartbeat (any valid command also counts as one)
//   'T' a = mode     0 = send at once, 1 = send on the firmware's own tick; b = the tick in 0.5 ms
//   'S' a = 0/1/2    Serial1's speed: 115,200 / 500,000 / 1,000,000 (answered, then switched)
//
// The dead-man: something is down and no valid command came for 1 s -> everything up.

#include <Keyboard.h>
#include <Mouse.h>

static const uint8_t SOF_CMD = 0xA5, SOF_ANS = 0x5A;
static const uint32_t DEADMAN_US = 1000000UL;
static const uint8_t QN = 32;

struct Cmd { uint8_t op, a, b, seq; Stream *src; };
static Cmd q[QN];
static uint8_t qh = 0, qt = 0;

struct Parser { uint8_t buf[6]; uint8_t n; };
static Parser pUsb, pTtl;

static uint8_t mode = 0;
static uint32_t periodUs = 7500, nextTick = 0;
static uint32_t lastRx = 0;
static uint8_t keysDown[32];           // one bit a key code
static uint8_t buttonsDown = 0;

static bool anythingDown() {
  if (buttonsDown) return true;
  for (uint8_t i = 0; i < 32; i++) if (keysDown[i]) return true;
  return false;
}

static void answer(Stream *s, uint8_t seq, uint8_t status, uint32_t t) {
  uint8_t o[8] = { SOF_ANS, seq, status, (uint8_t)t, (uint8_t)(t >> 8), (uint8_t)(t >> 16), (uint8_t)(t >> 24), 0 };
  for (uint8_t i = 0; i < 7; i++) o[7] ^= o[i];
  s->write(o, 8);
}

static void releaseEverything() {
  Keyboard.releaseAll();
  Mouse.release(MOUSE_LEFT | MOUSE_RIGHT | MOUSE_MIDDLE);
  memset(keysDown, 0, sizeof keysDown);
  buttonsDown = 0;
  qh = qt = 0;
}

static void act(const Cmd &c) {          // one HID event, then its answer with the time it was sent
  switch (c.op) {
    case 'D': Keyboard.press(c.a);   keysDown[c.a >> 3] |=  (1 << (c.a & 7)); break;
    case 'U': Keyboard.release(c.a); keysDown[c.a >> 3] &= ~(1 << (c.a & 7)); break;
    case 'M': Mouse.move((int8_t)c.a, (int8_t)c.b, 0); break;
    case 'B': Mouse.press(c.a);   buttonsDown |=  c.a; break;
    case 'b': Mouse.release(c.a); buttonsDown &= ~c.a; break;
  }
  answer(c.src, c.seq, 0, micros());
}

static void handle(const Cmd &c) {
  lastRx = micros();
  switch (c.op) {
    case 'D': case 'U': case 'M': case 'B': case 'b':
      if (mode == 0) { act(c); return; }
      {
        uint8_t nt = (qt + 1) % QN;
        if (nt == qh) { answer(c.src, c.seq, 1, micros()); return; }
        q[qt] = c; qt = nt;
      }
      return;
    case 'R': releaseEverything(); break;
    case 'H': break;
    case 'T':
      mode = c.a ? 1 : 0;
      if (c.b) periodUs = (uint32_t)c.b * 500UL;
      nextTick = micros() + periodUs;
      break;
    case 'S': {
      answer(c.src, c.seq, 0, micros());
      Serial1.flush();
      Serial1.end();
      Serial1.begin(c.a == 2 ? 1000000UL : c.a == 1 ? 500000UL : 115200UL);
      return;
    }
    default: answer(c.src, c.seq, 2, micros()); return;
  }
  answer(c.src, c.seq, 0, micros());
}

static void feed(Stream &s, Parser &p) {
  while (s.available()) {
    uint8_t ch = s.read();
    if (p.n == 0 && ch != SOF_CMD) continue;
    p.buf[p.n++] = ch;
    if (p.n < 6) continue;
    uint8_t x = 0;
    for (uint8_t i = 0; i < 5; i++) x ^= p.buf[i];
    if (x == p.buf[5]) {
      Cmd c = { p.buf[1], p.buf[2], p.buf[3], p.buf[4], &s };
      p.n = 0;
      handle(c);
    } else {                             // a bad frame: look for the next start byte inside it
      uint8_t k = 1;
      while (k < 6 && p.buf[k] != SOF_CMD) k++;
      for (uint8_t i = k; i < 6; i++) p.buf[i - k] = p.buf[i];
      p.n = 6 - k;
    }
  }
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(115200);
  Keyboard.begin();
  Mouse.begin();
  memset(keysDown, 0, sizeof keysDown);
  pUsb.n = pTtl.n = 0;
  lastRx = micros();
}

void loop() {
  feed(Serial, pUsb);
  feed(Serial1, pTtl);
  uint32_t now = micros();
  if (mode == 1 && (int32_t)(now - nextTick) >= 0) {
    while (qh != qt) { act(q[qh]); qh = (qh + 1) % QN; }
    nextTick += periodUs;
    if ((int32_t)(micros() - nextTick) >= 0) nextTick = micros() + periodUs;   // fell behind: start again
  }
  if ((uint32_t)(now - lastRx) > DEADMAN_US && anythingDown()) {
    releaseEverything();
    answer(&Serial, 0, 0xDD, micros());
    answer(&Serial1, 0, 0xDD, micros());
    lastRx = micros();
  }
}
