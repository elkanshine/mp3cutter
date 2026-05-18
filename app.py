#!/usr/bin/env python3
"""
MP3 Cutter — by Claude
Flow: Load MP3 → Input start/end time → Convert to ms → Slice audio → Export hasil
"""

import os
import sys
import argparse

def parse_time(time_str: str) -> int:
    """
    Convert time string ke milliseconds.
    Format yang didukung:
      - "MM:SS"       → menit:detik
      - "HH:MM:SS"   → jam:menit:detik
      - "SS"          → detik saja
      - "SS.mmm"      → detik + milidetik
    """
    time_str = time_str.strip()

    if ":" in time_str:
        parts = time_str.split(":")
        if len(parts) == 2:
            minutes, seconds = parts
            hours = 0
        elif len(parts) == 3:
            hours, minutes, seconds = parts
        else:
            raise ValueError(f"Format waktu tidak valid: '{time_str}'")

        hours   = int(hours)
        minutes = int(minutes)
        # detik bisa berupa float, misal "05.500"
        sec_parts = seconds.split(".")
        secs_int  = int(sec_parts[0])
        millis    = int(sec_parts[1].ljust(3, "0")[:3]) if len(sec_parts) == 2 else 0

        total_ms = (hours * 3600 + minutes * 60 + secs_int) * 1000 + millis
    else:
        sec_parts = time_str.split(".")
        secs_int  = int(sec_parts[0])
        millis    = int(sec_parts[1].ljust(3, "0")[:3]) if len(sec_parts) == 2 else 0
        total_ms  = secs_int * 1000 + millis

    return total_ms


def ms_to_str(ms: int) -> str:
    """Konversi milliseconds ke string HH:MM:SS.mmm"""
    millis   = ms % 1000
    seconds  = (ms // 1000) % 60
    minutes  = (ms // 60_000) % 60
    hours    = ms // 3_600_000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def cut_mp3(input_path: str, start_str: str, end_str: str, output_path: str = None) -> str:
    """
    Potong file MP3 dari start sampai end, lalu simpan ke output_path.
    Returns: path file hasil.
    """
    try:
        from pydub import AudioSegment
    except ImportError:
        print("❌  pydub belum terinstall. Jalankan: pip install pydub")
        sys.exit(1)

    # ── 1. Load MP3 ──────────────────────────────────────────────
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"File tidak ditemukan: {input_path}")

    print(f"\n🎵  Memuat  : {input_path}")
    audio = AudioSegment.from_mp3(input_path)
    duration_ms = len(audio)
    print(f"⏱   Durasi  : {ms_to_str(duration_ms)} ({duration_ms} ms)")

    # ── 2. Parse waktu → milliseconds ────────────────────────────
    start_ms = parse_time(start_str)
    end_ms   = parse_time(end_str)
    print(f"\n✂️   Start   : {ms_to_str(start_ms)} ({start_ms} ms)")
    print(f"✂️   End     : {ms_to_str(end_ms)} ({end_ms} ms)")

    # Validasi
    if start_ms < 0:
        raise ValueError("Waktu mulai tidak boleh negatif.")
    if end_ms > duration_ms:
        print(f"⚠️   End ({ms_to_str(end_ms)}) melebihi durasi audio. Dipotong ke akhir file.")
        end_ms = duration_ms
    if start_ms >= end_ms:
        raise ValueError(f"Waktu mulai ({ms_to_str(start_ms)}) harus lebih kecil dari waktu akhir ({ms_to_str(end_ms)}).")

    # ── 3. Slice audio ───────────────────────────────────────────
    print(f"\n🔪  Memotong segmen selama {ms_to_str(end_ms - start_ms)} ...")
    sliced = audio[start_ms:end_ms]

    # ── 4. Export hasil ──────────────────────────────────────────
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        tag = f"_{start_str.replace(':', '-')}_{end_str.replace(':', '-')}"
        output_path = base + tag + (ext if ext else ".mp3")

    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    sliced.export(output_path, format="mp3")
    size_kb = os.path.getsize(output_path) / 1024
    print(f"\n✅  Berhasil disimpan: {output_path}")
    print(f"📦  Ukuran file      : {size_kb:.1f} KB")
    return output_path


# ─────────────────────────────────────────────────────────────────
#  Mode interaktif (tanpa argumen)
# ─────────────────────────────────────────────────────────────────

def interactive_mode():
    print("=" * 55)
    print("       🎵  MP3 Cutter — Mode Interaktif")
    print("=" * 55)
    print("Format waktu: MM:SS  |  HH:MM:SS  |  detik  |  detik.milidetik")
    print()

    input_path = input("📂  Path file MP3  : ").strip().strip('"').strip("'")

    start_str  = input("⏩  Waktu mulai    : ").strip()
    end_str    = input("⏹   Waktu akhir    : ").strip()

    out_default = ""
    output_raw  = input(f"💾  Simpan ke (Enter=otomatis): ").strip()
    output_path = output_raw if output_raw else None

    try:
        result = cut_mp3(input_path, start_str, end_str, output_path)
        print(f"\n🎉  Selesai! File tersimpan di:\n    {os.path.abspath(result)}\n")
    except Exception as e:
        print(f"\n❌  Error: {e}\n")
        sys.exit(1)


# ─────────────────────────────────────────────────────────────────
#  CLI dengan argumen
# ─────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) == 1:
        # Tidak ada argumen → mode interaktif
        interactive_mode()
        return

    parser = argparse.ArgumentParser(
        prog="mp3_cutter",
        description="Potong file MP3 berdasarkan waktu mulai dan akhir.",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
Contoh penggunaan:
  python mp3_cutter.py lagu.mp3 1:30 3:00
  python mp3_cutter.py lagu.mp3 0:30 1:45.500 -o hasil.mp3
  python mp3_cutter.py lagu.mp3 90 180

Format waktu:
  MM:SS          → 1:30  = 1 menit 30 detik
  HH:MM:SS       → 0:01:30 = 1 menit 30 detik
  detik          → 90 = 90 detik
  detik.milidet  → 90.500 = 90 detik 500 ms
"""
    )
    parser.add_argument("input",   help="Path file MP3 input")
    parser.add_argument("start",   help="Waktu mulai (MM:SS atau detik)")
    parser.add_argument("end",     help="Waktu akhir (MM:SS atau detik)")
    parser.add_argument("-o", "--output", default=None,
                        help="Path file output (opsional)")

    args = parser.parse_args()

    try:
        result = cut_mp3(args.input, args.start, args.end, args.output)
        print(f"\n🎉  Selesai! File tersimpan di:\n    {os.path.abspath(result)}\n")
    except Exception as e:
        print(f"\n❌  Error: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
