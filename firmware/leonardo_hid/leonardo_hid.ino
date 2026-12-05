// leonardo_hid - PLAN-second-pc.md, test P2: a prototype, not the final sender.
//
// The Leonardo is a USB keyboard + mouse for the PC its USB plug is in: logi_hid.h lays its HID side out as a
// Logitech Unifying receiver's; its ids and strings come from the board entry it is built for (firmware/README.md).
// Commands come in over
// Serial1 (pins 0 / 1, from the USB-to-TTL adapter) or over Serial (its own USB serial port, for
// bench tests); each is answered on the port it came from with the Leonardo's own clock (micros).
//
// Command, 6 bytes:  0xA5  op  a  b  seq  xor(of the 5 before)
// Answer,  8 bytes:  0x5A  seq  status  micros (4, little endian)  xor(of the 7 before)
//   status 0 = done, 1 = queue full, 2 = unknown op or key, 0xDD = the dead-man fired (unasked, seq 0)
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

#include "logi_hid.h"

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
static uint8_t keyRep[8];              // the keyboard's report: modifiers, 0, six key usages

// A command's key code (the Arduino Keyboard library's: ASCII, 0x80.. modifiers, 0x88.. = usage + 136) ->
// the HID usage, or a modifier bit in *mod; both 0 = a key this firmware does not know.
static uint8_t usageOf(uint8_t k, uint8_t *mod) {
  *mod = 0;
  if (k >= 136) return k - 136;
  if (k >= 128) { *mod = 1 << (k - 128); return 0; }
  if (k >= 'a' && k <= 'z') return 4 + (k - 'a');
  if (k >= 'A' && k <= 'Z') return 4 + (k - 'A');
  if (k >= '1' && k <= '9') return 30 + (k - '1');
  switch (k) {
    case '0': return 39;   case 10: return 40;    case 8: return 42;     case 9: return 43;    // enter, backspace, tab
    case ' ': return 44;   case '-': return 45;   case '=': return 46;   case '[': return 47;
    case ']': return 48;   case 92: return 49;    case ';': return 51;   case 39: return 52;   // backslash, quote
    case '`': return 53;   case ',': return 54;   case '.': return 55;   case '/': return 56;
  }
  return 0;
}

static bool key(uint8_t code, bool down) {
  uint8_t mod, u = usageOf(code, &mod);
  if (!u && !mod) return false;
  if (mod) {
    if (down) keyRep[0] |= mod; else keyRep[0] &= ~mod;
  } else {
    uint8_t at = 0, free = 0;                      // its place in the report, the first free place (1-based)
    for (uint8_t i = 2; i < 8; i++) {
      if (keyRep[i] == u) at = i;
      if (!keyRep[i] && !free) free = i;
    }
    if (down) {
      if (!at && !free) return false;              // six keys are down already
      if (!at) keyRep[free] = u;
    } else if (at) keyRep[at] = 0;
  }
  LogiHID().keyboard(keyRep);
  return true;
}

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
  memset(keyRep, 0, sizeof keyRep);
  LogiHID().keyboard(keyRep);
  if (buttonsDown) LogiHID().mouse(0, 0, 0, 0);
  memset(keysDown, 0, sizeof keysDown);
  buttonsDown = 0;
  qh = qt = 0;
}

static void act(const Cmd &c) {          // one HID event, then its answer with the time it was sent
  uint8_t status = 0;
  switch (c.op) {
    case 'D': if (key(c.a, true)) keysDown[c.a >> 3] |= (1 << (c.a & 7)); else status = 2; break;
    case 'U': if (key(c.a, false)) keysDown[c.a >> 3] &= ~(1 << (c.a & 7)); else status = 2; break;
    case 'M': LogiHID().mouse(buttonsDown, (int8_t)c.a, (int8_t)c.b, 0); break;
    case 'B': buttonsDown |=  c.a; LogiHID().mouse(buttonsDown, 0, 0, 0); break;
    case 'b': buttonsDown &= ~c.a; LogiHID().mouse(buttonsDown, 0, 0, 0); break;
  }
  answer(c.src, c.seq, status, micros());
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
#ifdef CDC_ENABLED                       // the board's own USB serial port: absent in a build with -DCDC_DISABLED
  Serial.begin(115200);
#endif
  Serial1.begin(115200);
  memset(keysDown, 0, sizeof keysDown);
  pUsb.n = pTtl.n = 0;
  lastRx = micros();
}

void loop() {
#ifdef CDC_ENABLED
  feed(Serial, pUsb);
#endif
  feed(Serial1, pTtl);
  uint32_t now = micros();
  if (mode == 1 && (int32_t)(now - nextTick) >= 0) {
    while (qh != qt) { act(q[qh]); qh = (qh + 1) % QN; }
    nextTick += periodUs;
    if ((int32_t)(micros() - nextTick) >= 0) nextTick = micros() + periodUs;   // fell behind: start again
  }
  if ((uint32_t)(now - lastRx) > DEADMAN_US && anythingDown()) {
    releaseEverything();
#ifdef CDC_ENABLED
    answer(&Serial, 0, 0xDD, micros());
#endif
    answer(&Serial1, 0, 0xDD, micros());
    lastRx = micros();
  }
}
