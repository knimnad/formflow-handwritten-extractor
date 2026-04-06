"""
English OCR — Client
======================
Sends an image or PDF to the running server.py and prints the result.

Usage:
    python ocr_client.py <path_to_image_or_pdf>
    python ocr_client.py image.jpg --port 5050
    python ocr_client.py scan.pdf --line-threshold 20
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Send an image/PDF to the OCR server.")
    parser.add_argument("input", help="Path to image or PDF file.")
    parser.add_argument("--port", type=int, default=5000, help="Server port (default: 5000).")
    parser.add_argument("--line-threshold", type=int, default=12, help="Line grouping threshold (default: 12).")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    url = f"http://127.0.0.1:{args.port}/ocr"
    payload = json.dumps({"path": str(input_path), "line_threshold": args.line_threshold}).encode()

    print(f"[CLIENT] Sending to server: {input_path.name}")

    try:
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            result = json.loads(resp.read())
    except ConnectionRefusedError:
        print("[ERROR] Server is not running. Start it with:  python server.py", file=sys.stderr)
        sys.exit(1)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            msg = json.loads(body).get("error", body)
        except Exception:
            msg = body
        print(f"[SERVER ERROR {e.code}] {msg}", file=sys.stderr)
        sys.exit(1)

    if "error" in result:
        print(f"[ERROR] {result['error']}", file=sys.stderr)
        sys.exit(1)

    print(f"\n--- Recognised text ({result['lines']} lines in {result['elapsed']}s) ---")
    print(result["text"] or "[No text detected]")
    print(f"\n[SAVED] {result['saved']}")


if __name__ == "__main__":
    main()
