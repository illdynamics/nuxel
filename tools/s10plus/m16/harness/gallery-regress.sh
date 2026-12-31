#!/bin/bash
# M14 gallery REST regressions via Nuxel Gallery app-bound token
exec >/root/m16/gallery-regress.log 2>&1
set -x
TOK=$(/root/m16/tok.sh org.nuxel.Photos)
echo "TOK=$TOK"
LIST=$(curl -s http://127.0.0.1:8080/api/v1/gallery/camera-list -H "Authorization: Bearer $TOK")
echo "$LIST" > /tmp/gl-list.json
head -c 400 /tmp/gl-list.json; echo
eval "$(python3 - << 'EOF'
import json, urllib.parse
d=json.load(open('/tmp/gl-list.json'))
items = d if isinstance(d,list) else (d.get('items') or d.get('captures') or d.get('media') or d.get('files') or [])
print(f"ITEM_COUNT={len(items)}")
if items: print("FIRST_ITEM_KEYS="+",".join(sorted(items[0].keys())))
def gid(it):
    for k in ('capture_id','id','name','file','path'):
        if k in it and it[k]: return str(it[k])
    return ''
def gname(it):
    p = gid(it)
    return p.split('/')[-1]
s = json.dumps(items).lower()
photos=[it for it in items if 'photo' in json.dumps(it).lower() or '.jpeg' in json.dumps(it).lower() or '.jpg' in json.dumps(it).lower()]
videos=[it for it in items if 'video' in json.dumps(it).lower() or '.mp4' in json.dumps(it).lower()]
if photos:
    it=photos[-1]; print(f"PHOTO_ID={urllib.parse.quote(gid(it))}"); print(f"PHOTO_NAME={gname(it)}")
if videos:
    it=videos[-1]; print(f"VIDEO_ID={urllib.parse.quote(gid(it))}"); print(f"VIDEO_NAME={gname(it)}")
EOF
)"
echo "---MEDIA_PHOTO_BYTES---"
curl -s "http://127.0.0.1:8080/api/v1/gallery/camera-media?capture_id=$PHOTO_ID" -H "Authorization: Bearer $TOK" -o /tmp/gl-photo.bin -w "photo_media_http=%{http_code} size=%{size_download}\n"
echo "api_sha=$(sha256sum /tmp/gl-photo.bin | cut -c1-16)"
[ -f "/home/nuxel/Pictures/Camera/$PHOTO_NAME" ] && echo "disk_sha=$(sha256sum "/home/nuxel/Pictures/Camera/$PHOTO_NAME" | cut -c1-16)" || echo "disk_path_missing PHOTO_NAME=$PHOTO_NAME"
echo "---MEDIA_VIDEO_RANGE_206---"
curl -s "http://127.0.0.1:8080/api/v1/gallery/camera-media?capture_id=$VIDEO_ID" -H "Authorization: Bearer $TOK" -H "Range: bytes=0-1023" -o /tmp/gl-vrange.bin -w "video_range_http=%{http_code} size=%{size_download}\n"
curl -s -D /tmp/gl-vhdr.txt -o /dev/null "http://127.0.0.1:8080/api/v1/gallery/camera-media?capture_id=$VIDEO_ID" -H "Authorization: Bearer $TOK" -H "Range: bytes=0-1023"; grep -iE "HTTP/|content-range|content-length" /tmp/gl-vhdr.txt
echo "---THUMB_PHOTO_VIDEO_ONLY_DESIGN---"
curl -s "http://127.0.0.1:8080/api/v1/gallery/camera-thumbnail?capture_id=$PHOTO_ID" -H "Authorization: Bearer $TOK" -o /dev/null -w "thumb_photo_http=%{http_code}\n"
curl -s "http://127.0.0.1:8080/api/v1/gallery/camera-thumbnail?capture_id=$VIDEO_ID" -H "Authorization: Bearer $TOK" -o /tmp/gl-thumb.jpg -w "thumb_video_http=%{http_code} size=%{size_download}\n"
head -c 3 /tmp/gl-thumb.jpg | od -An -tx1
echo "---CORS_PREFLIGHT---"
curl -s -i -X OPTIONS "http://127.0.0.1:8080/api/v1/gallery/camera-media?capture_id=$VIDEO_ID" -H "Origin: http://localhost:8000" -H "Access-Control-Request-Method: GET" | head -8
echo "---QTOKEN_DIRECT_URL---"
curl -s "http://127.0.0.1:8080/api/v1/gallery/camera-media?capture_id=$VIDEO_ID&t=$TOK" -o /tmp/gl-qtok.bin -w "qtoken_http=%{http_code} size=%{size_download}\n"
echo GALLERY_REGRESS_DONE
