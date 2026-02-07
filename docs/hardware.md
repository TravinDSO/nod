# Hardware Setup

## Raspberry Pi 5

| Spec | Value |
|---|---|
| Model | Raspberry Pi 5 |
| RAM | 8 GB |
| Storage | 32 GB+ microSD (Class 10 / A2 recommended) |
| OS | Raspberry Pi OS Lite 64-bit (Bookworm) |
| Power | USB-C, 5V 5A (official Pi 5 PSU recommended) |

The 8 GB model is required. Nod uses approximately 2.5 GB RAM at peak (LLM + embeddings + ChromaDB), and the OS and other processes need headroom.

## GPIO Pinout

```
        Pi 5 GPIO Header (selected pins)
        ---------------------------------
        Pin 1  [3.3V]        [5V]   Pin 2
        ...
        Pin 11 [GPIO17] <--- Button
        Pin 13 [GPIO27] <--- LED
        ...
        Pin 14 [GND]
        ...
```

| Component | GPIO | Physical Pin | Direction |
|---|---|---|---|
| Button | GPIO17 | Pin 11 | Input (pull-up enabled) |
| LED | GPIO27 | Pin 13 | Output |

### Button Wiring

Connect a momentary push button between **GPIO17 (pin 11)** and **GND (pin 14 or any GND pin)**.

```
GPIO17 (pin 11) ----[ Button ]---- GND (pin 14)
```

The software enables the internal pull-up resistor, so GPIO17 reads HIGH when the button is not pressed and LOW when pressed. No external resistor is needed.

### LED Wiring

Connect an LED with a **330 ohm resistor** between **GPIO27 (pin 13)** and **GND**.

```
GPIO27 (pin 13) ----[ 330 ohm ]----[ LED + ]----[ LED - ]---- GND
```

The LED indicates system state:
- **Solid on** -- recording audio
- **Blinking** -- processing (transcribing, generating, etc.)
- **Off** -- idle, ready for input

## USB Audio

The Pi 5 has no built-in audio input. You need a USB audio device for the microphone.

**Recommended microphones:**
- ReSpeaker USB Mic Array -- good quality, works out of the box on Pi OS
- Any USB sound card with 3.5mm mic input
- Any class-compliant USB microphone

**Speaker options:**
- 3.5mm speaker connected to a USB audio adapter
- USB speaker (class-compliant)
- Bluetooth speaker (possible but adds latency; not recommended)

**Tip:** Run `arecord -l` and `aplay -l` after connecting USB audio to verify the devices are detected. Note the card and device numbers for configuration.

## PiSugar 3 Plus Battery

The PiSugar 3 Plus provides portable power for Nod.

| Spec | Value |
|---|---|
| Battery capacity | 5000 mAh |
| Output | 5V 3A (sufficient for Pi 5 at moderate load) |
| Runtime estimate | ~4-5 hours (varies with query frequency) |
| Attachment | Mounts directly onto the GPIO header from below |
| Charging | USB-C, can charge while running |

**Installation:**
1. Attach the PiSugar board to the underside of the Pi, aligning with the GPIO header.
2. Secure with the provided screws or standoffs.
3. The PiSugar passes GPIO through, so the button and LED connections still work.

**Note:** The PiSugar communicates over I2C for battery status. Nod does not currently read battery level, but you can install the PiSugar web interface separately if needed.

## Enclosure Considerations

- Leave openings for the USB ports (for USB drives and audio devices), the microSD slot, and the USB-C power port.
- Mount the button on the top or side of the enclosure for easy access.
- Mount the LED so it is visible (drill a small hole or use a light pipe).
- Ensure ventilation -- the Pi 5 generates more heat than older models. Include vent holes or a small fan cutout.
- The PiSugar adds ~10mm below the Pi. Account for this in enclosure height.
- A simple 3D-printed case works well. STL files for Pi 5 cases are widely available and can be modified to add button/LED cutouts.
