# ESP32 Find My Tracker — a DIY AirTag for Windows

Turn a cheap **ESP32 board** into a tag on Apple's **Find My** network, and see where it is on a map.
One Windows app does everything. You don't need a Mac, an iPhone or any commands.

### [⬇️ Download FindMyTracker-Setup.exe](https://github.com/s-k-0-1/esp32-findmy-tracker/releases/latest)

<p align="center"><img src="docs/map-demo.svg" alt="The map in the app, with sample data" width="100%"></p>

- 🔌 **Easy to make a tag**: plug in a board, give it a name, done. The app detects the board type.
- 🗺️ **Map and history**: see the latest location and everywhere the tag was seen before.
- 🔒 **Private**: locations are encrypted, and only your PC has the key to read them.
- 💾 **Your data stays**: logging out, updating or uninstalling never deletes tags or history.
- ⏹️ **Nothing in the background**: closing the window stops everything.

---

## What you need

| | |
|---|---|
| **PC** | Windows 10 or 11 (64-bit) with internet |
| **Apple ID** | With two-factor authentication on. **Use a second Apple ID**, not your main one. |
| **Phone or Apple device** | To receive the 6-digit sign-in code |
| **Board** | See the table below, plus a USB **data** cable |
| **Power for the tag** | A power bank, or a LiPo battery with a TP4056 charger module |

| Board | Works? |
|---|---|
| ESP32-S3 (DevKitC, S3 Pro, S3 Mini) | ✅ Tested |
| ESP32 (DevKit, WROOM, WROVER, NodeMCU-32S) | 🧪 Supported, less tested |
| ESP32-C3 (C3 Mini, C3 SuperMini, DevKitM) | 🧪 Supported, less tested |
| ESP32-S2, ESP8266 (most "NodeMCU" boards) | ❌ No Bluetooth |
| ESP32-C6, ESP32-H2 | ❌ Not supported |

---

## Setup

<p align="center"><img src="docs/app-setup.svg" alt="Setup in 5 steps" width="100%"></p>

1. **Install.** [Download the installer](https://github.com/s-k-0-1/esp32-findmy-tracker/releases/latest) and run it.
   The app is not signed, so Windows may warn you: choose **More info > Run anyway**.
2. **One-time setup.** Click **Download**. The app gets one file (CoreADI) from Apple's own server. This is about 280 MB,
   and only a small part is kept.
3. **Sign in** with the Apple ID and type the 6-digit code quickly. Your password goes only to Apple and is not saved.
4. **Add a tag**, as shown below.
5. **Wait 30–60 minutes** for the first location. An iPhone has to pass near the tag.

### Add a tag

<p align="center"><img src="docs/app-add-tag.svg" alt="Adding a tag" width="100%"></p>

1. Plug the board into USB and click **Add tag**.
2. Choose the board and type a name, such as `bag`.
3. Click **Write to board**. Everything that was on the board is erased.

To write a tag again, use its existing name. It keeps the same key and history.

> ⚠️ **Back up your keys.** Copy the `FindMyTracker\keys` folder from your user folder to a USB stick. Without its key,
> a tag's locations can never be read again. Never share this folder.

---

## Everyday use

| To do this | Do this in the app |
|---|---|
| See where a tag is | Open the app. It updates when it opens and every 10 minutes. |
| Update now | **Refresh** |
| See older locations | Choose a longer time, up to **All history** |
| Save the history as a file | **Menu > Export history (CSV)** |
| Find your keys and data | **Menu > Open data folder** |
| Use another Apple ID | **Menu > Log out**, then sign in. Tags and history stay. |
| Bring tags from the script version | **Menu > Import tags from a folder** |

- **Open the app at least once a week.** Apple keeps locations for only about 7 days. The app saves what it
  fetches forever.
- **You will need to sign in again now and then**, because Apple ends the login after a while. Nothing is lost.

---

## Battery

The tag sends a short signal about once a minute and sleeps in between, so it uses little power.

```
LiPo 3.7 V ──► TP4056 B+ / B-
TP4056 OUT+ ──► board 5V / VIN
TP4056 OUT- ──► board GND
```

- Small boards (S3 Mini, C3 Mini) last longest. Power lights and USB chips on big boards drain the battery.
- Use a battery or TP4056 module with a protection circuit, and charge through the module's USB port.
- Some power banks switch off because the tag uses so little power.

---

## If something goes wrong

| Problem | What to do |
|---|---|
| Board is not in the list | Use a USB **data** cable. Install the CH340 or CP210x driver. |
| S3 Mini or C3 Mini disappears after writing | This is normal. To write it again, hold **BOOT** while plugging it in, then press **RST** when done. |
| "No answer from the board" | Hold **BOOT** while plugging it in and try again. |
| No locations | Check the tag has power, press **RST**, and wait near iPhones. Try a longer time range. |
| The app asks you to sign in again | Normal. Apple ended the login. |
| "This account has reached a limit" | Sign in to that Apple ID once at icloud.com or on an iPhone, then try again. |
| "Apple is limiting sign-ins" | Wait a few hours, then try **once**. |
| The window stays empty (Windows 10) | Install Microsoft's free [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). |

---

## How it works

<p align="center"><img src="docs/how-it-works.svg" alt="How it works" width="100%"></p>

1. The tag sends out its **public key** over Bluetooth, like an AirTag does.
2. Any iPhone nearby encrypts its own location with that key and sends it to Apple. Apple can't read it.
3. The app signs in with your Apple ID and downloads the encrypted locations.
4. Your PC decrypts them with the tag's **private key** and shows them on the map.

Apple only gives these locations to a Mac, so the app runs Apple's CoreADI library in a small emulator to sign in.

**Your data** is in `FindMyTracker` in your user folder: `keys\`, `history.db`, and `apple\` (your login).

---

## For developers

| Folder | What is in it |
|---|---|
| `app/` | The app: window, sign-in, board writing, installer |
| `firmware/` | Ready-made board firmware (no keys inside) |
| `patches/` | Small changes to macless-haystack |
| `docs/` | Diagrams and the [script version guide](docs/scripts.md) |

Build the installer (needs Git, Python 3.12 and [Inno Setup](https://jrsoftware.org/isinfo.php)):
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
powershell -ExecutionPolicy Bypass -File .\app\build.ps1
```
The result is `app\dist\FindMyTracker-Setup.exe`.

**Want the map on your phone, or history saved in the background?** The app can't do that, but the older
[script version](docs/scripts.md) can.

Built on [macless-haystack](https://github.com/dchristl/macless-haystack) and
[OpenHaystack](https://github.com/seemoo-lab/openhaystack).

---

## Legal and safety

- **Personal use only.** Track your **own** things: bags, bikes, keys, luggage.
  **Never track a person without their consent.** That is illegal in most countries.
- iPhones may show an *"Unknown accessory"* warning to people near the tag. That is how anti-stalking
  protection is meant to work.
- This project is not affiliated with or endorsed by Apple. "Find My", "AirTag" and "iPhone" are Apple
  trademarks. Use of the Find My network may be against Apple's terms. **Use at your own risk**, and
  with a secondary Apple ID.
- Don't sell devices built from this. It isn't certified hardware, and running a service that holds other people's
  Apple logins brings serious legal and security problems.

## License

[AGPL-3.0](LICENSE), the same as [macless-haystack](https://github.com/dchristl/macless-haystack), which this
project builds on and patches.
