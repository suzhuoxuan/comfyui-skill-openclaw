---
name: comfyui-skill-openclaw
description: "Generate AI images and short videos via ComfyUI from OpenClaw. Use when: (1) generating images with text-to-image workflows, (2) creating AI short videos / story sequences, (3) batch-generating visual content for social media, (4) any task requiring ComfyUI automation through OpenClaw. Supports txt2img, img2img, and animated/video workflows."
metadata:
  {
    "openclaw":
      {
        "emoji": "🎨",
        "requires": { "bins": ["python3"] },
      },
  }
---

# ComfyUI Skill for OpenClaw

Automate ComfyUI image/video generation from OpenClaw using the ComfyUI API.

## Prerequisites

- ComfyUI server running (default: http://127.0.0.1:8188)
- Python 3 with `requests` and `websocket-client` packages

## Quick Start

### Generate a single image

```bash
{baseDir}/scripts/generate_image.py \
  --prompt "a cyberpunk city at night, neon lights, rain" \
  --width 1024 --height 1024 \
  --output /tmp/output.png
```

### Generate a story sequence (AI short drama)

```bash
{baseDir}/scripts/generate_story.py \
  --story "A lonely robot discovers a flower growing in a post-apocalyptic wasteland" \
  --scenes 5 \
  --output-dir /tmp/my-story
```

## Scripts

### generate_image.py

Generate a single image from text prompt.

**Args:**
- `--prompt` / `-p`: Text prompt (required)
- `--negative-prompt` / `-n`: Negative prompt
- `--width` / `-W`: Image width (default: 1024)
- `--height` / `-H`: Image height (default: 1024)
- `--steps`: Sampling steps (default: 20)
- `--cfg`: CFG scale (default: 7.0)
- `--seed`: Random seed (-1 for random)
- `--model`: Checkpoint model name
- `--output` / `-o`: Output file path
- `--server`: ComfyUI server URL (default: http://127.0.0.1:8188)

### generate_story.py

Generate a sequence of images for a short AI drama/story.

**Args:**
- `--story` / `-s`: Story description (required)
- `--scenes`: Number of scenes (default: 5)
- `--output-dir` / `-o`: Output directory
- `--style`: Visual style prefix (e.g., "cinematic, 8k, highly detailed")
- `--server`: ComfyUI server URL

## Workflow Details

The skill uses ComfyUI's built-in API to queue and execute workflows:

1. **txt2img workflow**: Standard text-to-image with KSampler
2. **Story workflow**: Generates multiple scene prompts from a story, then renders each

## Notes

- Ensure ComfyUI is running before executing scripts
- Models must be available in ComfyUI's `models/checkpoints/` directory
- For video generation, use animatediff or video-specific workflows in ComfyUI
- The skill auto-detects available models if none specified
