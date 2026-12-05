// logi_hid.cpp - see logi_hid.h.
//
// What the core lets a sketch decide, and how it is done here without touching the installed core:
//   - the interfaces, their endpoints and report descriptors: a PluggableUSBModule (this one);
//   - the device descriptor (bcdDevice, no serial string, the device class): the core asks every plugged
//     module for a descriptor BEFORE it answers itself (USBCore.cpp, SendDescriptor), so getDescriptor()
//     answers the device descriptor too;
//   - the ids, the strings, the power: build flags from the board entry.
// What it does not let a sketch decide (still the core's): bMaxPacketSize0 64 (the receiver: 32), the
// configuration's string index 0 (the receiver: 4), the endpoints' real 64-byte buffers.

#include "logi_hid.h"

#if defined(USBCON)

#ifndef USB_BCD_DEVICE
#define USB_BCD_DEVICE 0x100
#endif
#ifndef KBD_INTERVAL             // bInterval, in ms on a full-speed device: how often the host asks each endpoint
#define KBD_INTERVAL 8
#endif
#ifndef MOUSE_INTERVAL
#define MOUSE_INTERVAL 2
#endif
#ifndef VENDOR_INTERVAL
#define VENDOR_INTERVAL 2
#endif

#define REQ_GET_REPORT 0x01
#define REQ_GET_IDLE 0x02
#define REQ_GET_PROTOCOL 0x03
#define REQ_SET_REPORT 0x09
#define REQ_SET_IDLE 0x0A
#define REQ_SET_PROTOCOL 0x0B
#define DESC_HID_REPORT 0x22

// Interface 0: the boot keyboard, no report id. In: modifiers, a constant byte, 6 keys (usages 0..0xA4).
// Out: 5 LEDs.
static const uint8_t kbdDesc[] PROGMEM = {
  0x05, 0x01, 0x09, 0x06, 0xA1, 0x01,             // Generic Desktop / Keyboard, Application
  0x05, 0x07, 0x19, 0xE0, 0x29, 0xE7,             //   the 8 modifiers
  0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x08, 0x81, 0x02,
  0x81, 0x03,                                     //   a constant byte
  0x95, 0x05, 0x05, 0x08, 0x19, 0x01, 0x29, 0x05, 0x91, 0x02,   // 5 LEDs out
  0x95, 0x01, 0x75, 0x03, 0x91, 0x01,             //   3 bits of padding
  0x95, 0x06, 0x75, 0x08, 0x15, 0x00, 0x26, 0xA4, 0x00,         // 6 keys
  0x05, 0x07, 0x19, 0x00, 0x2A, 0xA4, 0x00, 0x81, 0x00,
  0xC0
};

// Interface 1: the mouse (report 2: 16 buttons, X and Y of 12 bits, wheel, sideways wheel), consumer keys
// (report 3), system keys (report 4), a vendor collection (report 8).
static const uint8_t mouseDesc[] PROGMEM = {
  0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x85, 0x02, 0x09, 0x01, 0xA1, 0x00,
  0x05, 0x09, 0x19, 0x01, 0x29, 0x10, 0x15, 0x00, 0x25, 0x01, 0x95, 0x10, 0x75, 0x01, 0x81, 0x02,
  0x05, 0x01, 0x16, 0x01, 0xF8, 0x26, 0xFF, 0x07, 0x75, 0x0C, 0x95, 0x02, 0x09, 0x30, 0x09, 0x31, 0x81, 0x06,
  0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x01, 0x09, 0x38, 0x81, 0x06,
  0x05, 0x0C, 0x0A, 0x38, 0x02, 0x95, 0x01, 0x81, 0x06,
  0xC0, 0xC0,
  0x05, 0x0C, 0x09, 0x01, 0xA1, 0x01, 0x85, 0x03, 0x75, 0x10, 0x95, 0x02, 0x15, 0x01, 0x26, 0xFF, 0x02,
  0x19, 0x01, 0x2A, 0xFF, 0x02, 0x81, 0x00, 0xC0,
  0x05, 0x01, 0x09, 0x80, 0xA1, 0x01, 0x85, 0x04, 0x75, 0x02, 0x95, 0x01, 0x15, 0x01, 0x25, 0x03,
  0x09, 0x82, 0x09, 0x81, 0x09, 0x83, 0x81, 0x60, 0x75, 0x06, 0x81, 0x03, 0xC0,
  0x06, 0xBC, 0xFF, 0x09, 0x88, 0xA1, 0x01, 0x85, 0x08, 0x19, 0x01, 0x29, 0xFF, 0x15, 0x01, 0x26, 0xFF, 0x00,
  0x75, 0x08, 0x95, 0x01, 0x81, 0x00, 0xC0
};

// Interface 2: the receiver's own channel (reports 0x10 / 0x11 "HID++", 0x20 / 0x21 "DJ"). Described as the
// receiver describes it; nothing is ever sent on it and what the host writes is read and dropped.
static const uint8_t vendorDesc[] PROGMEM = {
  0x06, 0x00, 0xFF, 0x09, 0x01, 0xA1, 0x01, 0x85, 0x10, 0x75, 0x08, 0x95, 0x06, 0x15, 0x00, 0x26, 0xFF, 0x00,
  0x09, 0x01, 0x81, 0x00, 0x09, 0x01, 0x91, 0x00, 0xC0,
  0x06, 0x00, 0xFF, 0x09, 0x02, 0xA1, 0x01, 0x85, 0x11, 0x75, 0x08, 0x95, 0x13, 0x15, 0x00, 0x26, 0xFF, 0x00,
  0x09, 0x02, 0x81, 0x00, 0x09, 0x02, 0x91, 0x00, 0xC0,
  0x06, 0x00, 0xFF, 0x09, 0x04, 0xA1, 0x01, 0x85, 0x20, 0x75, 0x08, 0x95, 0x0E, 0x15, 0x00, 0x26, 0xFF, 0x00,
  0x09, 0x41, 0x81, 0x00, 0x09, 0x41, 0x91, 0x00,
  0x85, 0x21, 0x95, 0x1F, 0x15, 0x00, 0x26, 0xFF, 0x00, 0x09, 0x42, 0x81, 0x00, 0x09, 0x42, 0x91, 0x00, 0xC0
};

static_assert(sizeof(kbdDesc) == 59, "the receiver's keyboard report descriptor is 59 bytes");
static_assert(sizeof(mouseDesc) == 148, "the receiver's mouse report descriptor is 148 bytes");
static_assert(sizeof(vendorDesc) == 98, "the receiver's vendor report descriptor is 98 bytes");

// No serial string (index 0). With the serial port kept, the device must stay "miscellaneous / IAD" so that
// Windows binds the two CDC interfaces together; without it, class 00 as the receiver has.
#ifdef CDC_ENABLED
static const DeviceDescriptor devDesc PROGMEM =
  D_DEVICE(0xEF, 0x02, 0x01, 64, USB_VID, USB_PID, USB_BCD_DEVICE, IMANUFACTURER, IPRODUCT, 0, 1);
#else
static const DeviceDescriptor devDesc PROGMEM =
  D_DEVICE(0x00, 0x00, 0x00, 64, USB_VID, USB_PID, USB_BCD_DEVICE, IMANUFACTURER, IPRODUCT, 0, 1);
#endif

typedef struct {
  InterfaceDescriptor ifc;
  uint8_t hid[9];
  EndpointDescriptor in;
} HidBlock;

#define HID_DESC(_len) { 9, 0x21, 0x11, 0x01, 0, 1, DESC_HID_REPORT, lowByte(_len), highByte(_len) }
#define EP_IN(_n) ((uint8_t)(0x80 | (_n)))

LogiHID_ &LogiHID() {
  static LogiHID_ obj;
  return obj;
}

// The module must be plugged before main() attaches the USB device, i.e. during static initialisation.
static struct PlugEarly { PlugEarly() { LogiHID(); } } plugEarly;

LogiHID_::LogiHID_() : PluggableUSBModule(3, 3, epType), leds(0) {
  for (uint8_t i = 0; i < 3; i++) {
    epType[i] = EP_TYPE_INTERRUPT_IN;
    protocol[i] = 1;                              // report protocol
    idle[i] = 0;
  }
  memset(lastKeys, 0, sizeof lastKeys);
  PluggableUSB().plug(this);
}

int LogiHID_::getInterface(uint8_t *interfaceCount) {
  *interfaceCount += 3;
  const uint8_t i0 = pluggedInterface, e0 = pluggedEndpoint;
  HidBlock b[3] = {
    { D_INTERFACE(i0, 1, 0x03, 0x01, 0x01), HID_DESC(sizeof(kbdDesc)),
      D_ENDPOINT(EP_IN(e0), USB_ENDPOINT_TYPE_INTERRUPT, 8, KBD_INTERVAL) },
    { D_INTERFACE((uint8_t)(i0 + 1), 1, 0x03, 0x01, 0x02), HID_DESC(sizeof(mouseDesc)),
      D_ENDPOINT(EP_IN(e0 + 1), USB_ENDPOINT_TYPE_INTERRUPT, 8, MOUSE_INTERVAL) },
    { D_INTERFACE((uint8_t)(i0 + 2), 1, 0x03, 0x00, 0x00), HID_DESC(sizeof(vendorDesc)),
      D_ENDPOINT(EP_IN(e0 + 2), USB_ENDPOINT_TYPE_INTERRUPT, 32, VENDOR_INTERVAL) },
  };
  return USB_SendControl(0, b, sizeof(b));
}

int LogiHID_::getDescriptor(USBSetup &setup) {
  if (setup.bmRequestType == REQUEST_DEVICETOHOST && setup.wValueH == USB_DEVICE_DESCRIPTOR_TYPE)
    return USB_SendControl(TRANSFER_PGM, &devDesc, sizeof(devDesc));
  if (setup.bmRequestType != REQUEST_DEVICETOHOST_STANDARD_INTERFACE || setup.wValueH != DESC_HID_REPORT)
    return 0;
  if (setup.wIndex < pluggedInterface || setup.wIndex > pluggedInterface + 2)
    return 0;
  const uint8_t i = setup.wIndex - pluggedInterface;
  protocol[i] = 1;                                // as the core's HID: Windows assumes report protocol
  if (i == 0) return USB_SendControl(TRANSFER_PGM, kbdDesc, sizeof(kbdDesc));
  if (i == 1) return USB_SendControl(TRANSFER_PGM, mouseDesc, sizeof(mouseDesc));
  return USB_SendControl(TRANSFER_PGM, vendorDesc, sizeof(vendorDesc));
}

bool LogiHID_::setup(USBSetup &setup) {
  if (setup.wIndex < pluggedInterface || setup.wIndex > pluggedInterface + 2)
    return false;
  const uint8_t i = setup.wIndex - pluggedInterface;
  if (setup.bmRequestType == REQUEST_DEVICETOHOST_CLASS_INTERFACE) {
    switch (setup.bRequest) {
      case REQ_GET_PROTOCOL: USB_SendControl(0, &protocol[i], 1); return true;
      case REQ_GET_IDLE:     USB_SendControl(0, &idle[i], 1); return true;
      case REQ_GET_REPORT:
        if (i == 0) { USB_SendControl(0, lastKeys, sizeof lastKeys); return true; }
        return false;
    }
    return false;
  }
  if (setup.bmRequestType == REQUEST_HOSTTODEVICE_CLASS_INTERFACE) {
    switch (setup.bRequest) {
      case REQ_SET_PROTOCOL: protocol[i] = setup.wValueL; return true;
      case REQ_SET_IDLE:     idle[i] = setup.wValueH; return true;
      case REQ_SET_REPORT: {
        uint8_t buf[32];
        uint8_t n = setup.wLength > sizeof buf ? sizeof buf : (uint8_t)setup.wLength;
        if (n) USB_RecvControl(buf, n);
        if (i == 0 && n == 1) leds = buf[0];      // the keyboard's LEDs; anything else is dropped
        return true;
      }
    }
  }
  return false;
}

uint8_t LogiHID_::getShortName(char *name) {      // would feed the serial string: there is none
  (void)name;
  return 0;
}

void LogiHID_::keyboard(const uint8_t report[8]) {
  memcpy(lastKeys, report, 8);
  USB_Send(pluggedEndpoint | TRANSFER_RELEASE, report, 8);
}

void LogiHID_::mouse(uint16_t buttons, int16_t dx, int16_t dy, int8_t wheel) {
  const uint16_t x = (uint16_t)dx & 0x0FFF, y = (uint16_t)dy & 0x0FFF;
  const uint8_t r[8] = { 0x02, lowByte(buttons), highByte(buttons), (uint8_t)x,
                         (uint8_t)((x >> 8) | ((y & 0x0F) << 4)), (uint8_t)(y >> 4), (uint8_t)wheel, 0 };
  USB_Send((uint8_t)(pluggedEndpoint + 1) | TRANSFER_RELEASE, r, sizeof r);
}

#endif
