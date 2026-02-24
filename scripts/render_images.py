#!/usr/bin/env py
# LEGACY (API-based renderer). Not used in clipboard workflow.
"""
LEGACY (API-based renderer). Not used in the interrupt-driven clipboard workflow.

Render pending image jobs from images/image-index.json using OpenAI Images API.
Usage examples:
  py scripts/render_images.py --limit 4
  py scripts/render_images.py --id img-garrik-001 --force
  py scripts/render_images.py --dry-run
"""
import os
import json
import argparse
from pathlib import Path
import base64
import time

try:
    import openai
except Exception:
    openai = None

ROOT = Path(__file__).resolve().parents[1]
IMAGES_INDEX = ROOT / 'images' / 'image-index.json'


def read_index():
    if not IMAGES_INDEX.exists():
        return {'images': []}
    return json.loads(IMAGES_INDEX.read_text(encoding='utf-8'))


def write_index(data):
    IMAGES_INDEX.parent.mkdir(parents=True, exist_ok=True)
    IMAGES_INDEX.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')


def render_job(job, force=False, dry_run=False):
    # Ensure file path
    fp = ROOT / job['file_path']
    if fp.exists() and not force:
        return (False, 'exists')
    if dry_run:
        return (True, 'dry-run')

    prompt = job.get('prompt') or ''
    size = job.get('size') or '1024x1024'

    # require API key
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        return (False, 'missing OPENAI_API_KEY')

    if openai is None:
        return (False, 'openai package not installed')

    try:
        # new OpenAI client usage
        from openai import OpenAI
        client = OpenAI(api_key=key)
        # call the images.generate endpoint
        resp = client.images.generate(
            model="gpt-image-1",
            prompt=prompt,
            size=size
        )
        # result may contain b64_json in resp.data[0].b64_json
        data = resp.data[0]
        b64 = getattr(data, 'b64_json', None) or data.get('b64_json')
        if not b64:
            url = getattr(data, 'url', None) or data.get('url')
            if url:
                return (False, f'rendered_url:{url}')
            return (False, 'no image data returned')
        img = base64.b64decode(b64)
        fp.parent.mkdir(parents=True, exist_ok=True)
        with open(fp, 'wb') as f:
            f.write(img)
        return (True, None)
    except Exception as e:
        return (False, str(e))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--limit', type=int, default=4, help='Maximum jobs to render (default 4)')
    p.add_argument('--force', action='store_true', help='Overwrite existing files')
    p.add_argument('--id', help='Process single job by id')
    p.add_argument('--dry-run', action='store_true', help="Don't call API or write files; show what would run")
    args = p.parse_args()

    data = read_index()
    jobs = data.get('images', [])
    # filter pending
    if args.id:
        jobs = [j for j in jobs if j.get('id') == args.id]
    else:
        jobs = [j for j in jobs if j.get('status') == 'pending']

    if not args.id:
        jobs = jobs[: args.limit if args.limit and args.limit > 0 else None]

    if not jobs:
        print('No matching jobs to process.')
        return

    changed = False
    for job in jobs:
        jid = job.get('id')
        print(f'Processing job {jid} (owner: {job.get("owner_type")}/{job.get("owner_id")})')
        ok, info = render_job(job, force=args.force, dry_run=args.dry_run)
        if args.dry_run:
            print(f'  dry-run -> would call API for prompt length {len(job.get("prompt", ""))} chars; file {job.get("file_path")}')
            continue
        if ok:
            job['status'] = 'rendered'
            job['error'] = None
            print(f'  rendered -> {job.get("file_path")}')
            changed = True
        else:
            job['status'] = 'failed'
            job['error'] = str(info)
            print(f'  failed -> {info}')
            changed = True
        # be polite with API rate limits
        time.sleep(1)

    if changed:
        write_index(data)
        print('Index updated.')


if __name__ == '__main__':
    main()
