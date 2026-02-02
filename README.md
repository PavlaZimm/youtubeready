# YouTube Transcription App

Aplikace pro automatický přepis YouTube videí do textu.

## Funkce

- **Automatické stahování titulků** - pokud video má titulky, stáhne je (rychlé)
- **Whisper AI transkripce** - pokud titulky nejsou dostupné, použije OpenAI Whisper (spolehlivé)
- **Podpora více jazyků** - preferuje češtinu, angličtinu a slovenštinu
- **Webové rozhraní** - jednoduché a přehledné UI
- **Export** - kopírování do schránky nebo stažení jako TXT

## Požadavky

- Python 3.9+
- ffmpeg (pro zpracování audia)

### Instalace ffmpeg

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
Stáhněte z https://ffmpeg.org/download.html

## Rychlá instalace (doporučeno)

**Linux/macOS:**
```bash
chmod +x setup.sh
./setup.sh
```

**Windows:**
```cmd
setup.bat
```

Setup skript automaticky:
- Zkontroluje Python a ffmpeg
- Vytvoří virtuální prostředí
- Nainstaluje všechny závislosti

## Manuální instalace

1. Naklonujte repozitář:
```bash
git clone <repo-url>
cd youtubeready
```

2. Vytvořte virtuální prostředí:
```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
# nebo
venv\Scripts\activate  # Windows
```

3. Nainstalujte závislosti:
```bash
pip install -r requirements.txt
```

## Spuštění

```bash
python run.py
```

Poté otevřete http://localhost:8000 v prohlížeči.

## API Endpointy

### GET /
Hlavní webové rozhraní.

### POST /api/video-info
Získá informace o videu.

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID"
}
```

### POST /api/transcribe
Přepíše video (synchronně).

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "use_whisper": true
}
```

### POST /api/transcribe/async
Spustí asynchronní přepis (pro dlouhá videa).

### GET /api/transcribe/status/{job_id}
Zjistí stav asynchronního přepisu.

## Jak to funguje

1. **Zadáte URL** - vložíte odkaz na YouTube video
2. **Kontrola titulků** - aplikace se pokusí stáhnout existující titulky
3. **Whisper fallback** - pokud titulky nejsou k dispozici, stáhne audio a použije Whisper AI
4. **Výsledek** - zobrazí přepis, který můžete kopírovat nebo stáhnout

## Poznámky

- Pro delší videa může Whisper transkripce trvat několik minut
- Whisper model "base" nabízí dobrý poměr rychlosti a přesnosti
- Pro lepší přesnost lze v kódu změnit na model "medium" nebo "large"
