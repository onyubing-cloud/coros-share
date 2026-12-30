#!/usr/bin/env python3
"""Generate share card image (900x1200) from COROS data JSON passed as argv[1] file,
or fetch fresh if no arg. Outputs card.png next to this script and to ~/workspace/your_files/."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
from PIL import Image, ImageDraw, ImageFont
import qrcode

URL = "https://onyubing-cloud.github.io/coros-share/"
HERE = os.path.dirname(os.path.abspath(__file__))
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
TYPE_ZH = {'Outdoor Run':'户外跑步','Run':'跑步','Running':'跑步','Trail Run':'越野跑','Track Run':'田径场跑步','Indoor Run':'室内跑步','Walk':'步行','Walking':'步行','Hike':'徒步','Hiking':'徒步','Bike':'骑行','Cycling':'骑行','Outdoor Bike':'户外骑行','Swim':'游泳','Swimming':'游泳','Strength':'力量训练','Strength Training':'力量训练','Yoga':'瑜伽','HIIT':'高强度间歇训练'}

def font(path, size):
    return ImageFont.truetype(path, size, index=2)  # SC face in TTC

def main():
    if len(sys.argv) > 1:
        data = json.load(open(sys.argv[1]))
    else:
        data = json.loads(subprocess.check_output(['python3', os.path.join(HERE, 'fetch.py')], text=True))
    days = data['days']; acts = data['activities']
    latest = acts[0] if acts else {}
    def avg(k):
        v = [d[k] for d in days if d.get(k) is not None]
        return sum(v)/len(v) if v else None
    avg_steps = avg('steps'); avg_sleep = avg('sleepMin')
    sleep_txt = f"{int(avg_sleep//60)}小时{int(avg_sleep%60):02d}分" if avg_sleep else '-'

    W, H = 900, 1200
    bg, ink, sub, accent = (246,241,231), (28,26,23), (138,129,117), (228,87,46)
    img = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(img)
    d.text((56, 48), "我的运动数据", font=font(BOLD, 54), fill=ink)
    d.text((58, 122), f"高驰手表 · 更新于 {data['updatedAt']}", font=font(REG, 26), fill=sub)

    # black hero card
    d.rounded_rectangle([48, 180, W-48, 500], radius=32, fill=(22,19,15))
    typ = TYPE_ZH.get(str(latest.get('type','')).strip(), latest.get('type',''))
    d.text((88, 216), f"最近活动 · {typ} · {latest.get('date','')}", font=font(REG, 28), fill=(201,189,166))
    big = str(latest.get('distanceKm','-'))
    d.text((84, 262), big, font=font(BOLD, 130), fill=(246,241,231))
    bw = d.textlength(big, font=font(BOLD, 130))
    d.text((92+bw, 348), "公里", font=font(BOLD, 40), fill=(201,189,166))
    meta = f"时长 {latest.get('duration','-')}   配速 {latest.get('pace','-')}"
    meta2 = f"平均心率 {latest.get('avgHr','-')} 次/分   热量 {latest.get('calories','-')} 千卡"
    d.text((88, 418), meta, font=font(REG, 30), fill=(216,207,190))
    d.text((88, 456), meta2, font=font(REG, 30), fill=(216,207,190))

    # three stat cards
    stats = [("静息心率", str(data.get('restingHrCurrent') or '-'), "次/分"),
             ("日均步数", f"{int(avg_steps):,}" if avg_steps else '-', "近7天"),
             ("日均睡眠", sleep_txt, "近7天")]
    cw = (W - 96 - 24) / 3
    for i, (label, val, unit) in enumerate(stats):
        x = 48 + i*(cw+12)
        d.rounded_rectangle([x, 528, x+cw, 680], radius=24, fill=(255,255,255))
        d.text((x+cw/2, 552), label, font=font(REG, 26), fill=sub, anchor='ma')
        d.text((x+cw/2, 592), val, font=font(BOLD, 44), fill=ink, anchor='ma')
        d.text((x+cw/2, 646), unit, font=font(REG, 22), fill=sub, anchor='ma')

    # 7-day steps bars
    d.text((56, 716), "近7天步数", font=font(BOLD, 34), fill=ink)
    maxsteps = max((x.get('steps') or 0) for x in days) or 1
    chart_top, chart_bot = 790, 960
    bw2 = (W - 112) / max(len(days), 1)
    for i, day in enumerate(days):
        steps = day.get('steps') or 0
        h = max(6, (chart_bot-chart_top) * steps / maxsteps)
        x = 56 + i*bw2
        d.rounded_rectangle([x+10, chart_bot-h, x+bw2-10, chart_bot], radius=8, fill=accent)
        d.text((x+bw2/2, chart_bot-h-34), f"{steps/1000:.1f}k", font=font(REG, 22), fill=ink, anchor='ma')
        d.text((x+bw2/2, chart_bot+10), day['date'][5:], font=font(REG, 22), fill=sub, anchor='ma')

    # QR bottom-left + text
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2, box_size=10)
    qr.add_data(URL); qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert('RGB').resize((168, 168), Image.NEAREST)
    d.rounded_rectangle([48, 1004, 48+184, 1004+184], radius=20, fill=(255,255,255))
    img.paste(qr_img, (56, 1012))
    d.text((276, 1052), "扫码查看实时数据", font=font(BOLD, 40), fill=ink)
    d.text((276, 1112), "每小时自动更新 · 无轨迹与位置信息", font=font(REG, 26), fill=sub)

    # square thumbnail for og:image (WeChat link card)
    T = 600
    th = Image.new('RGB', (T, T), (22,19,15))
    td = ImageDraw.Draw(th)
    td.text((44, 40), "运动数据", font=font(BOLD, 56), fill=(246,241,231))
    td.text((46, 112), f"{typ} · {latest.get('date','')}", font=font(REG, 30), fill=(201,189,166))
    td.text((40, 168), big, font=font(BOLD, 170), fill=(246,241,231))
    bw3 = td.textlength(big, font=font(BOLD, 170))
    td.text((52+bw3, 292), "公里", font=font(BOLD, 44), fill=(201,189,166))
    td.text((46, 368), f"日均 {int(avg_steps):,} 步 · 静息心率 {data.get('restingHrCurrent') or '-'}", font=font(REG, 32), fill=(216,207,190))
    ct, cb = 440, 540
    bw4 = (T-92)/max(len(days),1)
    for i, day in enumerate(days):
        steps = day.get('steps') or 0
        h = max(6, (cb-ct)*steps/maxsteps)
        x = 46 + i*bw4
        td.rounded_rectangle([x+6, cb-h, x+bw4-6, cb], radius=6, fill=accent)
    th.save(os.path.join(HERE, 'thumb.png'))

    out1 = os.path.join(HERE, 'card.png')
    img.save(out1)
    out2 = os.path.expanduser('~/workspace/your_files/高驰数据卡片.png')
    os.makedirs(os.path.dirname(out2), exist_ok=True)
    img.save(out2)
    print(out1, os.path.getsize(out1))

if __name__ == '__main__':
    main()
