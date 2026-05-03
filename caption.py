"""Generate social captions for LomwongCafe with Gemini."""

from __future__ import annotations

import argparse
import os
import sys
from textwrap import dedent

try:
    from dotenv import load_dotenv
    from google import genai
except ModuleNotFoundError as exc:
    missing_package = exc.name or "dependency"
    print(
        f"ไม่พบ package `{missing_package}`\n"
        "ติดตั้งก่อนด้วยคำสั่ง: pip install -r requirements.txt",
        file=sys.stderr,
    )
    raise SystemExit(1) from exc


DEFAULT_MODEL = "gemini-2.5-flash"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="สร้างแคปชั่น 3 สไตล์สำหรับ LomwongCafe ด้วย Gemini API"
    )
    parser.add_argument("--menu", help='ชื่อเมนู เช่น "ลาเต้เย็น"')
    parser.add_argument("--price", help='ราคา เช่น "65" หรือ "65 บาท"')
    parser.add_argument(
        "--note",
        default="",
        help='รายละเอียดเสริม เช่น "เผ็ดกลาง" หรือ "เมนูแนะนำคืนนี้"',
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Gemini model ที่ต้องการใช้ (ค่าเริ่มต้น: {DEFAULT_MODEL})",
    )
    return parser.parse_args()


def prompt_for_missing(value: str | None, label: str) -> str:
    if value:
        return value.strip()

    if not sys.stdin.isatty():
        print(
            f"ไม่พบข้อมูล `{label}`\n"
            f"ใส่ผ่าน argument เช่น: python caption.py --menu \"ลาเต้เย็น\" --price 65",
            file=sys.stderr,
        )
        raise SystemExit(2)

    answer = input(f"{label}: ").strip()
    if not answer:
        print(f"ต้องใส่ข้อมูล `{label}` ก่อนรันโปรแกรม", file=sys.stderr)
        raise SystemExit(2)
    return answer


def normalize_price(price: str) -> str:
    cleaned = price.strip()
    if "บาท" in cleaned or "฿" in cleaned:
        return cleaned
    return f"{cleaned} บาท"


def get_api_key() -> str:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print(
            "ไม่พบ GEMINI_API_KEY ใน environment\n"
            "วิธีแก้:\n"
            "1. สร้างไฟล์ .env ในโฟลเดอร์โปรเจกต์\n"
            "2. ใส่ GEMINI_API_KEY=your_api_key_here\n"
            "3. รันใหม่อีกครั้ง\n\n"
            "หมายเหตุ: ห้าม commit ไฟล์ .env ขึ้น GitHub",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return api_key


def build_prompt(menu: str, price: str, note: str) -> str:
    note_line = f"- รายละเอียดเสริม: {note}" if note else "- รายละเอียดเสริม: ไม่มี"

    return dedent(
        f"""
        คุณคือ copywriter สำหรับ LomwongCafe ร้านคาเฟ่ที่ขายอาหารและเครื่องดื่ม
        เปิดช่วงเย็นถึง 22:00 โทนร้านอบอุ่น เป็นกันเอง เหมาะกับคนแวะกินหลังเลิกเรียน/เลิกงาน

        ช่วยสร้างแคปชั่นภาษาไทยสำหรับโพสต์ Instagram/Facebook จากข้อมูลนี้:
        - เมนู: {menu}
        - ราคา: {price}
        {note_line}

        ขอผลลัพธ์ 3 สไตล์ โดยใช้รูปแบบนี้เท่านั้น:
        อบอุ่นช่วงเย็น: ...
        เรียบเท่: ...
        สนุกเป็นกันเอง: ...

        เงื่อนไข:
        - แต่ละแคปชั่นยาวไม่เกิน 2 บรรทัด
        - ภาษาไทย casual อ่านแล้วอยากแวะร้าน
        - ใส่ชื่อเมนูและราคาให้ครบ
        - พูดถึงบรรยากาศเย็น/ร้านเปิดถึง 22:00 ได้ถ้าเหมาะสม
        - ห้ามแต่งข้อมูลเกินจากที่ให้ เช่น โปรโมชัน ส่วนลด หรือสาขา
        """
    ).strip()


def generate_captions(menu: str, price: str, note: str, model: str) -> str:
    api_key = get_api_key()
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=build_prompt(menu=menu, price=price, note=note),
    )
    text = (response.text or "").strip()
    if not text:
        print("Gemini ไม่ได้ส่งข้อความกลับมา ลองรันใหม่อีกครั้ง", file=sys.stderr)
        raise SystemExit(1)
    return text


def main() -> None:
    args = parse_args()
    menu = prompt_for_missing(args.menu, "menu")
    price = normalize_price(prompt_for_missing(args.price, "price"))
    note = args.note.strip()

    try:
        captions = generate_captions(
            menu=menu,
            price=price,
            note=note,
            model=args.model,
        )
    except Exception as exc:  # noqa: BLE001 - CLI should show a friendly message.
        print(
            "เรียก Gemini API ไม่สำเร็จ\n"
            f"รายละเอียด: {exc}\n"
            "เช็กว่า API key ถูกต้อง, ยังใช้งานได้, และอินเทอร์เน็ตพร้อม",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    print("\nLomwongCafe caption ideas")
    print("-" * 28)
    print(captions)


if __name__ == "__main__":
    main()
