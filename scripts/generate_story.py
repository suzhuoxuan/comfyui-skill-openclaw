#!/usr/bin/env python3
"""
Generate a short AI drama/story as a sequence of images.
Usage:
    python generate_story.py -s "A robot finds a flower" --scenes 5 -o /tmp/story
"""

import argparse
import json
import os
import random
import sys
import time
import urllib.request
import urllib.parse


def get_args():
    p = argparse.ArgumentParser(description="Generate AI short story/drama via ComfyUI")
    p.add_argument("--story", "-s", required=True, help="Story description")
    p.add_argument("--scenes", type=int, default=5, help="Number of scenes (default: 5)")
    p.add_argument("--output-dir", "-o", default="/tmp/ai-story", help="Output directory")
    p.add_argument("--style", default="cinematic, highly detailed, 8k, dramatic lighting", help="Visual style prefix")
    p.add_argument("--model", "-m", default=None, help="Checkpoint model name")
    p.add_argument("--width", "-W", type=int, default=1024, help="Image width")
    p.add_argument("--height", "-H", type=int, default=1024, help="Image height")
    p.add_argument("--steps", type=int, default=25, help="Sampling steps")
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


def generate_scene_prompts(story, num_scenes):
    """Generate scene descriptions from a story."""
    # Simple scene breakdown - in production, could use LLM
    scenes = []
    
    # Story templates for common narrative arcs
    templates = [
        "Opening scene establishing the setting",
        "Introduction of the main character",
        "The inciting incident or discovery",
        "Rising action and conflict",
        "Climax - the turning point",
        "Resolution and emotional payoff",
    ]
    
    # Generate scene prompts based on story
    story_keywords = story.lower()
    
    for i in range(min(num_scenes, len(templates))):
        scene_desc = f"Scene {i+1}: {templates[i]}. {story}"
        scenes.append(scene_desc)
    
    # If more scenes requested, add variations
    while len(scenes) < num_scenes:
        idx = len(scenes)
        scenes.append(f"Scene {idx+1}: Continuation of {story}. Detailed view, emotional moment.")
    
    return scenes[:num_scenes]


def build_workflow(prompt, negative_prompt, width, height, steps, cfg, seed, model):
    """Build a txt2img workflow for ComfyUI."""
    model = model or "sd_xl_base_1.0.safetensors"
    
    workflow = {
        "1": {
            "inputs": {"ckpt_name": model},
            "class_type": "CheckpointLoaderSimple",
        },
        "2": {
            "inputs": {"text": prompt, "clip": ["1", 1]},
            "class_type": "CLIPTextEncode",
        },
        "3": {
            "inputs": {"text": negative_prompt, "clip": ["1", 1]},
            "class_type": "CLIPTextEncode",
        },
        "4": {
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1,
            },
            "class_type": "EmptyLatentImage",
        },
        "5": {
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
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
            "inputs": {"filename_prefix": "StoryScene", "images": ["6", 0]},
            "class_type": "SaveImage",
        },
    }
    return workflow


def generate_single_image(server, prompt, negative_prompt, width, height, steps, cfg, seed, model, output_path):
    """Generate a single image and save it."""
    workflow = build_workflow(prompt, negative_prompt, width, height, steps, cfg, seed, model)
    
    result = queue_prompt(server, workflow)
    prompt_id = result.get("prompt_id")
    
    # Poll for completion
    max_wait = 300
    waited = 0
    while waited < max_wait:
        time.sleep(2)
        waited += 2
        try:
            history = get_history(server, prompt_id)
            if prompt_id in history:
                outputs = history[prompt_id].get("outputs", {})
                for node_id, node_output in outputs.items():
                    if "images" in node_output:
                        image_data = node_output["images"][0]
                        img_bytes = get_image(
                            server,
                            image_data["filename"],
                            image_data.get("subfolder", ""),
                            image_data.get("type", "output"),
                        )
                        os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
                        with open(output_path, "wb") as f:
                            f.write(img_bytes)
                        return True
        except Exception:
            continue
    
    return False


def main():
    args = get_args()
    
    print(f"🎬 Generating AI Short Drama")
    print(f"   Story: {args.story}")
    print(f"   Scenes: {args.scenes}")
    print(f"   Server: {args.server}")
    print()
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Generate scene prompts
    scenes = generate_scene_prompts(args.story, args.scenes)
    
    # Generate each scene
    generated_files = []
    negative_prompt = "blurry, low quality, distorted, ugly, deformed"
    
    for i, scene_desc in enumerate(scenes):
        print(f"📸 Scene {i+1}/{args.scenes}: {scene_desc[:60]}...")
        
        # Combine style with scene description
        full_prompt = f"{args.style}, {scene_desc}"
        seed = random.randint(0, 2**32 - 1)
        
        output_path = os.path.join(args.output_dir, f"scene_{i+1:02d}.png")
        
        success = generate_single_image(
            args.server,
            full_prompt,
            negative_prompt,
            args.width,
            args.height,
            args.steps,
            7.0,
            seed,
            args.model,
            output_path,
        )
        
        if success:
            print(f"   ✅ Saved: {output_path}")
            generated_files.append(output_path)
        else:
            print(f"   ❌ Failed to generate scene {i+1}")
        
        print()
    
    # Create story metadata
    story_meta = {
        "title": args.story,
        "scenes": args.scenes,
        "generated_files": generated_files,
        "style": args.style,
    }
    
    meta_path = os.path.join(args.output_dir, "story.json")
    with open(meta_path, "w") as f:
        json.dump(story_meta, f, indent=2)
    
    print(f"🎉 Story generation complete!")
    print(f"   Output directory: {args.output_dir}")
    print(f"   Generated {len(generated_files)} scenes")
    print(f"   Metadata: {meta_path}")
    
    # List all files
    print(f"\n📁 Generated files:")
    for f in sorted(generated_files):
        print(f"   - {os.path.basename(f)}")


if __name__ == "__main__":
    main()
