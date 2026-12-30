# Audio troubleshooting (Windows)

Faizi's voice input needs a microphone that Windows itself can see. If the
mic does not work anywhere in Windows, it will not work in Faizi either —
fix Windows first, then test Faizi. Typing always works without a mic.

## Quick test

1. Open **Settings → System → Sound**.
2. Under **Input**, pick your microphone and speak. The level bar should move.
3. Under **Output**, play the test sound on your speakers/headphones.

If neither input nor output devices appear (or only Bluetooth devices work),
the problem is usually the onboard audio driver, a disabled audio device, or
the front-panel audio connector — not Faizi.

## If only Bluetooth audio works

Bluetooth headsets carry their own audio hardware, so they can work even when
the PC's built-in sound chip does not. Work through these in order:

1. **Device Manager** → expand **Sound, video and game controllers**.
   - Look for your onboard device (often Realtek / High Definition Audio).
   - Yellow warning mark: right-click → **Update driver** → search automatically,
     or install the audio driver from your motherboard/laptop maker's official
     support page for your exact model. Avoid random "driver updater" sites.
   - Device missing entirely: check **View → Show hidden devices**, and check
     the BIOS/UEFI setup that onboard audio (HD Audio) is **Enabled**.
2. **Services**: press `Win+R`, run `services.msc`, and confirm **Windows Audio**
   is Running and set to Automatic.
3. **Rear vs front jacks**: test the rear motherboard jacks first. If the rear
   jacks work but the front case jacks do not, the front-panel HD Audio cable
   inside the case is probably unplugged or loose.
4. **USB microphones** are separate devices and do not use the audio jacks.
   If Windows says "USB device not recognized", try a rear USB port directly
   (no hub), restart once, and check Device Manager for an unknown device.
   Most USB mics are plug-and-play and need no downloaded driver.
5. Restart after any driver change, then repeat the quick test above.

## Using Faizi meanwhile

- **Typing mode** needs no audio hardware at all.
- A **Bluetooth headset** with a mic works fine for voice input and spoken
  replies — select it as the default input/output device in Sound settings
  before starting Faizi.
