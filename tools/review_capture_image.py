import pandas as pd
import os
import math
import requests
import pymysql
from bs4 import BeautifulSoup
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps

# config에서 필요한 경로 임포트
from config import DATAS_DIR, INPUT_DIR, PROJ_ROOT, TMP_DIR
import hashlib

# ── 디자인 상수 (Amazon 리뷰 원본 스타일 완벽 대응) ─────────
CARD_WIDTH = 1024
SCALE_FACTOR = 1.0

BG_COLOR = (255, 255, 255)
TEXT_BLACK = (15, 17, 17)        # 일반 리뷰 텍스트, 이름, 제목
TEXT_DARK_GREY = (86, 89, 89)    # 날짜, 장소, Report 등
TEXT_LIGHT_GREY = (200, 200, 200)# 파이프(|) 구분선 색상
ORANGE_VERIFIED = (196, 85, 0)       # Amazon Verified Purchase 색상 (#C45500)
STAR_GOLD = (255, 164, 28)           # Amazon 꽉 찬 별 색상 (#FFA41C)
STAR_EMPTY_BORDER = (213, 217, 217)  # Amazon 빈 별 테두리 색상
BUTTON_BORDER = (213, 217, 217)
PROFILE_BG = (230, 230, 230)

ASSET_DIR = os.path.join(PROJ_ROOT, "tools", "asset")
FONT_DIR = os.path.join(ASSET_DIR, "fonts") 

# ── DB 유틸 함수 ────────────────────────────────────────────────────────
def get_html_from_db(review_id):
    # TODO: 아래의 연결 정보를 실제 환경에 맞게 수정해주세요.
    DB_HOST = "34.22.94.192"
    DB_USER = "badr"
    DB_PASS = "Dotgodie--69"
    DB_NAME = "dotgodie"
    DB_PORT = 3306

    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASS,
            database=DB_NAME,
            port=DB_PORT,
            cursorclass=pymysql.cursors.DictCursor  # 결과를 딕셔너리 형태로 반환
        )
        with conn.cursor() as cursor:
            cursor.execute("SELECT meta FROM amazon_reviews WHERE review_id = %s", (review_id,))
            result = cursor.fetchone()
            if result and 'meta' in result:
                return result['meta']
    except Exception as e:
        print(f"DB 데이터 불러오기 에러 ({review_id}): {e}")
    finally:
        try:
            conn.close()
        except:
            pass
    return None

# ── 폰트 캐싱 함수 ────────────────────────────────────────────────────────
def get_font(font_type, size):
    font_files = {
        "regular": "amazonember_rg.ttf",
        "bold": "amazonember_bd.ttf",
        "italic": "amazonember_lt.ttf"
    }
    font_name = font_files.get(font_type, "amazonember_rg.ttf")
    font_path = os.path.join(FONT_DIR, font_name)
    
    fallback = "arialbd.ttf" if font_type == "bold" else "arial.ttf"
    try:
        return ImageFont.truetype(font_path, int(size * SCALE_FACTOR))
    except:
        try:
            return ImageFont.truetype(fallback, int(size * SCALE_FACTOR))
        except:
            return ImageFont.load_default()

# ── 리뷰 카드 그리기 메인 프로세스 ──────────────────────────────────────────
def create_review_card(review_id, html_snippet, output_path):
    soup = BeautifulSoup(html_snippet, 'html.parser')
    
    # 1. 정보 추출 (HTML 파싱)
    # --- 이름 ---
    name_tag = soup.find('span', class_='a-profile-name')
    reviewer_name = name_tag.text.strip() if name_tag else "Amazon Customer"
    
    # --- 프로필 아바타 ---
    avatar_url = None
    avatar_div = soup.find('div', class_='a-profile-avatar')
    if avatar_div:
        img_tag = avatar_div.find('img')
        if img_tag:
            avatar_url = img_tag.get('data-src') or img_tag.get('src')
            if "grey-pixel.gif" in avatar_url and img_tag.get('data-src'):
                avatar_url = img_tag.get('data-src')
    
    # --- 별점 ---
    star_rating = 5
    rating_tag = soup.find('i', {'data-hook': 'review-star-rating'})
    if rating_tag:
        alt_span = rating_tag.find('span')
        if alt_span and "out of 5" in alt_span.text:
            try:
                star_rating = int(float(alt_span.text.split()[0]))
            except: pass
        else:
            for c in rating_tag.get('class', []):
                if c.startswith('a-star-'):
                    try: star_rating = int(c.replace('a-star-', ''))
                    except: pass
                    
    # --- 제목 ---
    title_tag = soup.find('a', {'data-hook': 'review-title'})
    if title_tag:
        spans = title_tag.find_all('span')
        title_text = spans[-1].text.strip() if spans else title_tag.text.strip()
        title_text = title_text.replace('5.0 out of 5 stars', '').strip()
    else:
        title_text = "Great product!"
        
    # --- 날짜 ---
    date_tag = soup.find('span', {'data-hook': 'review-date'})
    date_text = date_tag.text.strip() if date_tag else "Reviewed on Amazon"
    
    # --- 베리파이드 & 옵션 ---
    vp_tag = soup.find('span', {'data-hook': 'avp-badge'})
    has_vp = True if vp_tag else False
    
    variant_text = ""
    format_strip = soup.find('div', class_='review-format-strip')
    if format_strip:
        # Verified Purchase가 아닌 다른 태그를 옵션명으로 간주
        formats = format_strip.find_all('a', class_='a-size-mini')
        for f in formats:
            if 'avp-badge' not in f.get('data-hook', '') and f.text:
                variant_text = f.text.strip()
                break
                
    # --- 본문 ---
    body_tag = soup.find('span', {'data-hook': 'review-body'})
    review_body = body_tag.text.strip() if body_tag else "Excellent!"
    
    import glob
    # 썸네일 URL을 찾던 로직 삭제 (로컬 폴더에서 오프라인 로드하도록 변경)
            
    # --- Helpful Text 추출 ---
    helpful_tag = soup.find('span', {'data-hook': 'helpful-vote-statement'})
    if not helpful_tag:
        helpful_tag = soup.find('span', class_='cr-vote-text')
    helpful_text = helpful_tag.text.strip() if helpful_tag else ""

    # 2. 폰트 로드
    font_name = get_font("bold", 14)
    font_title = get_font("bold", 14)
    font_date = get_font("regular", 13)
    font_body = get_font("regular", 14)
    font_vp = get_font("bold", 13)
    
    MAX_HEIGHT = 4000 
    image = Image.new("RGB", (CARD_WIDTH, MAX_HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(image)
    
    margin_x = 20
    current_y = 20
    
    # --- Profile Picture & Name ---
    pfp_size = 34
    pfp_pos = (margin_x, current_y)
    pfp_image = None
    
    def get_cached_image(url):
        tmp_cache = os.path.join(TMP_DIR, "img_cache")
        os.makedirs(tmp_cache, exist_ok=True)
        h = hashlib.md5(url.encode()).hexdigest() + ".jpg"
        cp = os.path.join(tmp_cache, h)
        if os.path.exists(cp):
            return Image.open(cp)
        try:
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                i = Image.open(BytesIO(r.content)).convert("RGB")
                i.save(cp)
                return i
        except: pass
        return None

    if avatar_url:
        pfp_raw = get_cached_image(avatar_url)
        if pfp_raw:
            pfp_image = ImageOps.fit(pfp_raw, (pfp_size, pfp_size), Image.Resampling.LANCZOS)

    if pfp_image:
        mask = Image.new('L', (pfp_size, pfp_size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, pfp_size, pfp_size), fill=255)
        image.paste(pfp_image, pfp_pos, mask)
    else:
        draw.ellipse((pfp_pos[0], pfp_pos[1], pfp_pos[0]+pfp_size, pfp_pos[1]+pfp_size), fill=PROFILE_BG)

    # 이름 출력
    name_x = margin_x + pfp_size + 10
    name_y = current_y + (pfp_size - 14) // 2 
    draw.text((name_x, name_y), reviewer_name, font=font_name, fill=TEXT_BLACK)
    current_y += pfp_size + 8
    
    # --- Stars & Title ---
    star_size = 16
    def draw_star(sx, sy, size, filled):
        cx, cy = sx + size / 2, sy + size / 2
        R = size / 2
        r = R * 0.45  # 좀 더 통통한 아마존 느낌의 비율
        pts = []
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            radius = R if i % 2 == 0 else r
            pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
            
        if filled:
            draw.polygon(pts, fill=STAR_GOLD, outline=STAR_GOLD, width=1)
        else:
            # 빈 별은 회색 테두리, 채우기 없음
            draw.polygon(pts, fill=None, outline=STAR_EMPTY_BORDER, width=1)

    for i in range(5):
        # 간격 최소화 (아마존 스타일)
        draw_star(margin_x + i * (star_size + 1), current_y, star_size, i < star_rating)
        
    title_x = margin_x + 5 * (star_size + 1) + 8
    draw.text((title_x, current_y - 1), title_text, font=font_title, fill=TEXT_BLACK)
    current_y += star_size + 6 

    # --- Date ---
    draw.text((margin_x, current_y), date_text, font=font_date, fill=TEXT_DARK_GREY)
    current_y += 20
    
    # --- Color Variant & Verified Purchase ---
    cur_x = margin_x
    if variant_text:
        # "Color: "
        draw.text((cur_x, current_y), "Color: ", font=font_date, fill=TEXT_DARK_GREY)
        cur_x += int(font_date.getlength("Color: "))
        # Variant Value
        draw.text((cur_x, current_y), variant_text, font=font_date, fill=TEXT_DARK_GREY)
        cur_x += int(font_date.getlength(variant_text)) + 8
        # Pipe
        draw.text((cur_x, current_y), "|", font=font_date, fill=TEXT_LIGHT_GREY)
        cur_x += int(font_date.getlength("|")) + 8

    if has_vp:
        draw.text((cur_x, current_y), "Verified Purchase", font=font_vp, fill=ORANGE_VERIFIED)
    
    current_y += 24
    
    # --- Body Text (Word wrapper) ---
    max_text_width = CARD_WIDTH - margin_x * 2 - 10
    lines = []
    
    for para in review_body.split('\n'):
        if not para.strip():
            lines.append("")
            continue
        words = para.split(' ')
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word]) if current_line else word
            if font_body.getlength(test_line) <= max_text_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
            
    for line in lines:
        if line:
            draw.text((margin_x, current_y), line, font=font_body, fill=TEXT_BLACK)
        current_y += 20
        
    current_y += 12
    
    # --- Image Thumbnails (로컬 폴더에서 오프라인 로드) ---
    media_pattern = os.path.join(INPUT_DIR, "photos", f"{review_id}_*.jpg")
    image_files = sorted(glob.glob(media_pattern))
    
    thumbs = []
    thumb_size = 80
    if image_files:
        for f in image_files[:10]:
            try:
                img_raw = Image.open(f).convert("RGB")
                thumbs.append(ImageOps.fit(img_raw, (thumb_size, thumb_size), Image.Resampling.LANCZOS))
            except: pass
            
        if thumbs:
            tx = margin_x
            ty = current_y
            for t in thumbs:
                image.paste(t, (tx, ty))
                tx += t.width + 8
            current_y += thumb_size + 24
    else:
        current_y += 10 


    # --- Helpful Text ---
    if helpful_text:
        draw.text((margin_x, current_y), helpful_text, font=font_date, fill=TEXT_DARK_GREY)
        current_y += 24

    # --- Buttons (Helpful & Report) ---
    btn_text = "Helpful"
    padding_x = 24
    bx_w = int(font_date.getlength(btn_text)) + padding_x * 2
    bx_h = 32
    
    draw.rounded_rectangle([margin_x, current_y, margin_x + bx_w, current_y + bx_h], radius=16, outline=BUTTON_BORDER, width=1)
    
    bx_text_x = margin_x + padding_x
    bx_text_y = current_y + (bx_h - 13)//2 - 1
    draw.text((bx_text_x, bx_text_y), btn_text, font=font_date, fill=TEXT_BLACK)
    
    report_x = margin_x + bx_w + 16
    draw.text((report_x, bx_text_y), "|   Report", font=font_date, fill=TEXT_LIGHT_GREY)
    
    current_y += bx_h + 30
    
    # 렌더링 완료 및 파일 저장
    final_image = image.crop((0, 0, CARD_WIDTH, current_y))
    final_image.save(output_path)
    return output_path


def main():
    output_dir = os.path.join(DATAS_DIR, "review_cards")
    os.makedirs(output_dir, exist_ok=True)
    
    date_csv_path = os.path.join(INPUT_DIR, "cleaned_reviews.csv")
    csv_path = os.path.join(DATAS_DIR, "buying_guide_extracted.csv")
    
    df = pd.read_csv(csv_path) if os.path.exists(csv_path) else None
    date_df = pd.read_csv(date_csv_path) if os.path.exists(date_csv_path) else None
    
    if df is None or date_df is None:
        print("필수 CSV 파일이 없습니다.")
        return
        
    date_df = date_df[['review_id', 'date']].drop_duplicates()
    merged_df = df.merge(date_df, on='review_id', how='left')
    merged_df['date'] = pd.to_datetime(merged_df['date'], errors='coerce')
    merged_df = merged_df.sort_values(by='date', ascending=True).reset_index(drop=True)
    
    print(f"전체 {len(merged_df)}개의 카드에 대한 파일 생성 시작! (로컬 캐싱 적용)")
    success_count = 0
    
    # 전체 순회
    for idx, row in merged_df.iterrows():
        try:
            review_id = str(row['review_id']) if 'review_id' in row else f"idx_{idx}"
        except:
            review_id = f"idx_{idx}"
            
        out_file = os.path.join(output_dir, f"card_{review_id}.png")
        
        # 1. DB에서 HTML 질의
        html_snippet = get_html_from_db(review_id)
        
        # 2. 파싱 및 그리기
        if html_snippet:
            try:
                create_review_card(review_id, html_snippet, out_file)
                print(f"✅ 생성 성공: {out_file}")
                success_count += 1
            except Exception as e:
                print(f"그리기 실패 ({review_id}): {e}")
        else:
            print(f"DB에 데이터 없음 또는 연결 실패 패스 ({review_id})")
            
    print(f"🎉 렌더링 완료! {success_count}개의 카드가 추출/생성되었습니다.")

if __name__ == "__main__":
    main()