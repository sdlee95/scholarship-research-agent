#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hwpx-plan-report 빌더
원본 서식이 그대로 박힌 template.hwpx 의 {{키}} placeholder 를 값으로 치환해
같은 서식의 HWPX 보고서를 생성한다. (한컴 한글 전용 서식 100% 보존)

  python builder.py -c input.json -o 결과.hwpx

- 지정하지 않은 키는 defaults.json(=예시 원문)이 유지된다(부분 덮어쓰기).
- input.json 의 "전역치환" 은 치환 후 section0 전체에 문자열 단위로 적용
  (예: 부록 폼의 공모전명 일괄 교체).
"""
import argparse, datetime, json, os, re, sys, zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TPL = os.path.join(HERE, "template.hwpx")
DEFAULT_DEF = os.path.join(HERE, "defaults.json")


def _val_to_xml(v):
    """XML 이스케이프 + 줄바꿈(\\n) → HWPX lineBreak."""
    return escape(str(v)).replace("\n", "</hp:t><hp:lineBreak/><hp:t>")


def build(config_path, out_path=None, template_path=DEFAULT_TPL, defaults_path=DEFAULT_DEF):
    cfg = json.load(open(config_path, encoding="utf-8")) if config_path else {}
    meta = cfg.get("메타", {})
    variables = dict(cfg.get("변수", {}))
    global_repl = cfg.get("전역치환", {})

    defaults = {}
    if defaults_path and os.path.exists(defaults_path):
        defaults = json.load(open(defaults_path, encoding="utf-8"))

    # 부분 덮어쓰기: 기본값 위에 사용자 값
    merged = {**defaults, **variables}

    if out_path is None:
        out_path = os.path.join(os.getcwd(), meta.get("출력_파일명", "plan_report.hwpx"))

    zin = zipfile.ZipFile(template_path, "r")
    sec = zin.read("Contents/section0.xml").decode("utf-8")

    # 라인 레이아웃 캐시 제거(텍스트 변경 후 남으면 '변조됨' 오류) → 한글이 재계산
    sec = re.sub(r'<hp:linesegarray\b[^>]*>.*?</hp:linesegarray>', '', sec, flags=re.S)
    sec = re.sub(r'<hp:linesegarray\b[^>]*/>', '', sec)

    # 치환 (긴 키부터: prefix 충돌 방지)
    applied = 0
    for k in sorted(merged, key=len, reverse=True):
        token = "{{%s}}" % k
        if token in sec:
            sec = sec.replace(token, _val_to_xml(merged[k]))
            applied += 1
    leftover = sorted(set(re.findall(r"\{\{[^{}]+\}\}", sec)))

    # 전역 문자열 치환 (부록 폼의 공모전명/기관명 등 일괄 교체)
    for a, b in global_repl.items():
        sec = sec.replace(escape(str(a)), _val_to_xml(b))

    # content.hpf ModifiedDate 갱신
    hpf = zin.read("Contents/content.hpf").decode("utf-8")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    hpf = re.sub(r'(<opf:meta name="ModifiedDate"[^>]*>)[^<]*(</opf:meta>)',
                 r"\g<1>" + now + r"\g<2>", hpf, count=1)

    # 미리보기 텍스트
    prv = None
    title = merged.get("표지.제목")
    if title:
        prv = (str(merged.get("표지.회차", "")).strip() + "\n" + str(title).strip() + "\n").encode("utf-8")

    if os.path.exists(out_path):
        os.remove(out_path)
    with zipfile.ZipFile(out_path, "w") as zout:
        for info in zin.infolist():             # 원본 순서/압축방식 보존
            name = info.filename
            if name == "Contents/section0.xml":
                data = sec.encode("utf-8")
            elif name == "Contents/content.hpf":
                data = hpf.encode("utf-8")
            elif name == "Preview/PrvText.txt" and prv is not None:
                data = prv
            else:
                data = zin.read(name)
            zout.writestr(info, data)
    zin.close()

    return {
        "output": os.path.abspath(out_path),
        "필드_치환": applied,
        "잔존_placeholder": leftover,
        "PASS": len(leftover) == 0,
    }


def main():
    ap = argparse.ArgumentParser(description="HWPX 추진계획 보고서 빌더")
    ap.add_argument("-c", "--config", default=None, help="입력 JSON (없으면 예시 원문 그대로)")
    ap.add_argument("-o", "--output", default=None, help="출력 .hwpx")
    ap.add_argument("-t", "--template", default=DEFAULT_TPL)
    ap.add_argument("-d", "--defaults", default=DEFAULT_DEF)
    args = ap.parse_args()
    res = build(args.config, args.output, args.template, args.defaults)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if not res["PASS"]:
        sys.exit("FAIL: 잔존 placeholder → 위 키를 '변수' 에 추가하거나 defaults.json 확인")


if __name__ == "__main__":
    main()
