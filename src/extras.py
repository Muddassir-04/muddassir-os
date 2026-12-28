"""Optional hardware integrations. Never install or download dependencies."""
from pathlib import Path
import json
import threading


def dictate(events):
    """A single 10 second, user-triggered recording in memory only."""
    path = Path(__file__).resolve().parent / "voice-model"
    if not path.is_dir():
        events.put("Voice model missing")
        return
    try:
        import vosk
        import sounddevice as sd
        rec = vosk.KaldiRecognizer(vosk.Model(str(path)),16000)
        events.put("Recording for 10 seconds")
        words = []
        with sd.RawInputStream(samplerate=16000,channels=1,dtype="int16") as mic:
            for _ in range(100):
                audio,overflow = mic.read(1600)
                if overflow:
                    raise ValueError()
                if rec.AcceptWaveform(bytes(audio)):
                    words.append(json.loads(rec.Result())["text"])
        words.append(json.loads(rec.FinalResult())["text"])
        events.put(("voice"," ".join(words).strip()))
    except Exception:
        events.put("Voice unavailable")


def tray(events):
    from PIL import Image,ImageDraw
    import pystray
    image = Image.new("RGB",(64,64),"#102b36")
    ImageDraw.Draw(image).line([(10,50),(10,14),(32,36),(54,14),(54,50)],fill="#90e4cf",width=7)
    icon = pystray.Icon("Muddassir",image,"Muddassir OS",pystray.Menu(
        pystray.MenuItem("Quick dump",lambda:events.put("open"),default=True),
        pystray.MenuItem("Show desk",lambda:events.put("desk"))))
    threading.Thread(target=icon.run,daemon=True).start()
    return icon
