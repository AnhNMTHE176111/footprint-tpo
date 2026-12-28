# -*- coding: utf-8 -*-
"""Cập nhật lich_tin.csv: tin ĐỎ (High) của USD theo Forex Factory, dùng cho luật giờ tin (gio.py).

    python lay_lich_tin.py                 # tải lịch tuần này của Forex Factory rồi gộp vào file
    python lay_lich_tin.py a.json b.json   # gộp từ file JSON đã có (cùng định dạng với lịch tuần, hoặc {"events": […]})

Tin chỉ được thêm, không xoá tin cũ của những ngày nguồn không phủ; ngày có trong nguồn thì lấy theo nguồn mới (giờ có thể đã dời).
Các tin cùng giờ gộp thành một dòng. Tin không có giờ chính xác (phút không chia hết cho 5, ví dụ bầu cử) bị bỏ.
Lịch công khai chỉ có tuần hiện tại: muốn có ngày cũ phải có file JSON đã lưu."""
import json, os, sys, urllib.request
import pandas as pd

LICH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lich_tin.csv')
URL = 'https://nfs.faireconomy.media/ff_calendar_thisweek.json'


def tin_do(x):
    """Danh sách sự kiện → (bảng ngay, gio_ny, ten của tin đỏ USD; tập các ngày New York mà nguồn phủ)."""
    x = x['events'] if isinstance(x, dict) else x
    if not x:
        return pd.DataFrame(columns=['ngay', 'gio_ny', 'ten']), set()
    t = pd.to_datetime([e['date'] for e in x], utc=True).tz_convert('America/New_York')
    phu = {d.strftime('%Y-%m-%d') for d in pd.date_range(t.min().normalize(), t.max().normalize())}
    r = [(a.strftime('%Y-%m-%d'), a.strftime('%H:%M'), e['title']) for a, e in zip(t, x) if e['country'] == 'USD' and e['impact'] == 'High' and a.minute % 5 == 0]
    X = pd.DataFrame(sorted(set(r)), columns=['ngay', 'gio_ny', 'ten'])
    return X.groupby(['ngay', 'gio_ny'], as_index=False).ten.agg(', '.join) if len(X) else X, phu


def gop(cu, x):
    X, phu = tin_do(x)
    return pd.concat([cu[~cu.ngay.isin(phu)], X]).sort_values(['ngay', 'gio_ny'], ignore_index=True)


def main():
    L = pd.read_csv(LICH, dtype=str, encoding='utf-8-sig') if os.path.exists(LICH) else pd.DataFrame(columns=['ngay', 'gio_ny', 'ten'])
    if sys.argv[1:]:
        nguon = [json.load(open(p, encoding='utf-8')) for p in sys.argv[1:]]
    else:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
            nguon = [json.load(r)]
    for x in nguon:
        L = gop(L, x)
    L.to_csv(LICH, index=False, encoding='utf-8')
    print(f'{len(L)} mốc tin, {L.ngay.min()} → {L.ngay.max()} -> {LICH}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
