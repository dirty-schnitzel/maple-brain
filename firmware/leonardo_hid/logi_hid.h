// logi_hid - the Leonardo's HID side laid out as a Logitech Unifying receiver (046D:C52B) lays out its own:
// three HID interfaces - a boot keyboard, a boot mouse (with consumer / system / vendor collections), and the
// vendor "HID++" interface (present, silent). It replaces the Keyboard / Mouse / HID libraries.
//
// The values come from the user's own receiver (tools/hw/usb_dump.py, tools/hw/hid_caps.py; the dumps:
// F:\dev\maple-corpus\work\second-pc\usb-identity\). The vendor / product ids, the strings, bcdDevice and the
// power come from the board entry (firmware/hardware/maplebrain/avr/boards.txt), not from this file.
#pragma once

#include <Arduino.h>
#include "PluggableUSB.h"

#if defined(USBCON)

class LogiHID_ : public PluggableUSBModule {
public:
  LogiHID_();
  void keyboard(const uint8_t report[8]);                      // modifiers, 0, six key usages
  void mouse(uint16_t buttons, int16_t dx, int16_t dy, int8_t wheel);
  volatile uint8_t leds;                                       // what the host last set (Num / Caps / Scroll ...)

protected:
  int getInterface(uint8_t *interfaceCount);
  int getDescriptor(USBSetup &setup);
  bool setup(USBSetup &setup);
  uint8_t getShortName(char *name);

private:
  uint8_t epType[3];
  uint8_t protocol[3], idle[3];
  uint8_t lastKeys[8];
};

LogiHID_ &LogiHID();

#endif
