# ComfyUI Skill for OpenClaw

🎨 An OpenClaw skill for generating AI images and short videos via ComfyUI.

## Features

- **Text-to-Image**: Generate images from text prompts
- **AI Short Drama**: Create multi-scene visual stories
- **Batch Generation**: Generate multiple images in sequence
- **ComfyUI Integration**: Direct API integration with ComfyUI server

## Installation

1. Install the skill in OpenClaw:
   ```bash
   # Copy to OpenClaw skills directory
   cp -r comfyui-skill-openclaw ~/.openclaw/workspace/skills/
   ```

2. Ensure ComfyUI is running:
   ```bash
   cd /path/to/comfyui
   python main.py
   ```

## Usage

### Generate a single image

```bash
python scripts/generate_image.py \
  --prompt "a cyberpunk city at night, neon lights" \
  --output /tmp/output.png
```

### Generate an AI short drama

```bash
python scripts/generate_story.py \
  --story "A lonely robot discovers a flower in a wasteland" \
  --scenes 5 \
  --output-dir /tmp/my-story
```

## Requirements

- Python 3.8+
- ComfyUI server running (default: http://127.0.0.1:8188)
- ComfyUI models in `models/checkpoints/`

## License

MIT
