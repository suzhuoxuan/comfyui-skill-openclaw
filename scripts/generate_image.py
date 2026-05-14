#!/usr/bin/env python3
"""
Generate a single image via ComfyUI API.
Usage:
    python generate_image.py -p "a cyberpunk city" -o /tmp/out.png
"""

import argparse
import json
import os
import random
import sys
import time
import urllib.request
import uuid


def get_args():
    p = argparse.ArgumentParser(description="Generate image via ComfyUI")
    p.add_argument("--prompt", "-p", required=True, help="Text prompt")
    p.add_argument("--negative-prompt", "-n", default="", help="Negative prompt")
    p.add_argument("--width", "-W", type=int, default=1024, help="Image width")
    p.add_argument("--height", "-H", type=int, default=1024, help="Image height")
    p.add_argument("--steps", type=int, default=20, help="Sampling steps")
    p.add_argument("--cfg", type=float, default=7.0, help="CFG scale")
    p.add_argument("--seed", type=int, default=-1, help="Random seed (-1 = random)")
    p.add_argument("--model", "-m", default=None, help="Checkpoint model name")
    p.add_argument("--output", "-o", default="/tmp/comfyui_output.png", help="Output path")
    p.add_argument("--server", default="http://127.0.0.1:8188", help="ComfyUI server URL")
    return p.parse_args()


def queue_prompt(server, prompt):
    data = json.dumps({"prompt": prompt}).encode("utf-8")
    req = urllib.request.Request(
        f"{server}/prompt",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def get_history(server, prompt_id):
    url = f"{server}/history/{prompt_id}"
    with urllib.request.urlopen(url) as resp:
        return json.loads(resp.read())


def get_image(server, filename, subfolder, folder_type):
    url = f"{server}/view?filename={urllib.parse.quote(filename)}&subfolder={urllib.parse.quote(subfolder)}&type={folder_type}"
    with urllib.request.urlopen(url) as resp:
        return resp.read()


def build_workflow(args):
    """Build a simple txt2img workflow for ComfyUI."""
    seed = args.seed if args.seed >= 0 else random.randint(0, 2**32 - 1)
    
    # Try to detect model if not specified
    model = args.model or "sd_xl_base_1.0.safetensors"
    
    workflow = {
        "1": {
            "inputs": {"ckpt_name": model},
            "class_type": "CheckpointLoaderSimple",
        },
        "2": {
            "inputs": {"text": args.prompt, "clip": ["1", 1]},
            "class_type": "CLIPTextEncode",
        },
        "3": {
            "inputs": {"text": args.negative_prompt, "clip": ["1", 1]},
            "class_type": "CLIPTextEncode",
        },
        "4": {
            "inputs": {
                "width": args.width,
                "height": args.height,
                "batch_size": 1,
            },
            "class_type": "EmptyLatentImage",
        },
        "5": {
            "inputs": {
                "seed": seed,
                "steps": args.steps,
                "cfg": args.cfg,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
                "model": ["1", 0],
                "positive": ["2", 0],
                "negative": ["3", 0],
                "latent_image": ["4", 0],
            },
            "class_type": "KSampler",
        },
        "6": {
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]},
            "class_type": "VAEDecode",
        },
        "7": {
            "inputs": {"filename_prefix": "ComfyUI", "images": ["6", 0]},
            "class_type": "SaveImage",
        },
    }
    return workflow


def main():
    args = get_args()
    
    print(f"🎨 Generating image with prompt: {args.prompt}")
    print(f"   Server: {args.server}")
    
    workflow = build_workflow(args)
    
    # Queue the prompt
    try:
        result = queue_prompt(args.server, workflow)
        prompt_id = result.get("prompt_id")
        print(f"   Prompt ID: {prompt_id}")
    except Exception as e:
        print(f"❌ Failed to queue prompt: {e}")
        sys.exit(1)
    
    # Poll for completion
    print("   Waiting for generation...")
    max_wait = 300  # 5 minutes
    waited = 0
    while waited < max_wait:
        time.sleep(2)
        waited += 2
        try:
            history = get_history(args.server, prompt_id)
            if prompt_id in history:
                outputs = history[prompt_id].get("outputs", {})
                for node_id, node_output in outputs.items():
                    if "images" in node_output:
                        image_data = node_output["images"][0]
                        img_bytes = get_image(
                            args.server,
                            image_data["filename"],
                            image_data.get("subfolder", ""),
                            image_data.get("type", "output"),
                        )
                        os.makedirs(os.path.dirname(os.path.abspath(args.output)) or ".", exist_ok=True)
                        with open(args.output, "wb") as f:
                            f.write(img_bytes)
                        print(f"✅ Image saved to: {args.output}")
                        return
        except Exception as e:
            print(f"   Polling error: {e}")
            continue
    
    print("❌ Timeout waiting for image generation")
    sys.exit(1)


if __name__ == "__main__":
    main()
