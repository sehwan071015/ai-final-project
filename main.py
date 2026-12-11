# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import sys
from decimal import Decimal, InvalidOperation

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 시간을_분으로(원값):
    """시간 글자를 분 단위 정수로 바꾼다. 바꿀 수 없으면 ValueError."""
    문자열 = 원값.strip()
    try:
        if 문자열.endswith("분"):
            분값 = Decimal(문자열[:-1].strip())
        elif 문자열.endswith("시간"):
            분값 = Decimal(문자열[:-2].strip()) * 60
        else:
            분값 = Decimal(문자열)          # 단위가 없으면 분으로 본다
    except InvalidOperation:
        raise ValueError("숫자로 바꿀 수 없음: " + 원값)
    if not 분값.is_finite() or 분값 != 분값.to_integral_value():
        raise ValueError("분으로 딱 떨어지지 않음: " + 원값)
    return int(분값)


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = 시간을_분으로(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 분류별_집계_출력하기(남김, 제목, 단위, 기준):
    """한 가지 기준(합계 · 건수 · 최댓값)으로 분류별로 모아 큰 순서로 찍는다."""
    print()
    print(제목)

    집계 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 집계:
            if 기준 == "최댓값":
                집계[분류] = 값
            else:
                집계[분류] = 0

        if 기준 == "건수":
            집계[분류] += 1
        elif 기준 == "최댓값":
            if 값 > 집계[분류]:
                집계[분류] = 값
        else:
            집계[분류] += 값

    for 분류 in sorted(집계, key=집계.get, reverse=True):
        print("  %-12s %10s %s" % (
            분류, format(집계[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    분류별_집계_출력하기(남김, "[분류별 합계]", 단위, "합계")
    분류별_집계_출력하기(남김, "[분류별 건수]", "건", "건수")
    분류별_집계_출력하기(남김, "[분류별 최댓값]", 단위, "최댓값")

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 종목_찾기(남김, 이름):
    """남김 목록에서 이름이 같은 종목의 기록만 골라 돌려준다."""
    찾은_기록 = []
    for 날짜, 종목, 값 in 남김:
        if 종목 == 이름:
            찾은_기록.append((날짜, 종목, 값))
    return 찾은_기록


def 찾기_결과_출력하기(남김, 이름, 단위):
    """찾은 종목의 건수 · 합계 · 최댓값 · 평균을 찍는다. 없으면 있는 종목을 알려 준다."""
    이름 = 이름.strip()
    찾은_기록 = 종목_찾기(남김, 이름)

    print()
    if 찾은_기록:
        합계 = 0
        최댓값 = 찾은_기록[0][2]
        for 날짜, 종목, 값 in 찾은_기록:
            합계 += 값
            if 값 > 최댓값:
                최댓값 = 값

        건수 = len(찾은_기록)
        print("[%s 통계]" % 이름)
        print("건수: %d" % 건수)
        print("합계: %s %s" % (format(합계, ","), 단위))
        print("최댓값: %s %s" % (format(최댓값, ","), 단위))
        print("평균: %.1f %s" % (합계 / 건수, 단위))
    else:
        있는_종목 = []
        for 날짜, 종목, 값 in 남김:
            if 종목 not in 있는_종목:
                있는_종목.append(종목)
        print("%s 종목은 기록이 없습니다" % 이름)
        print("있는 종목: %s" % " · ".join(있는_종목))


def 결과_내보내기(남김, 경로):
    """종목별 합계, 건수, 최댓값을 CSV 파일로 저장한다."""
    집계 = {}
    for 날짜, 종목, 값 in 남김:
        if 종목 not in 집계:
            집계[종목] = {"합계": 0, "건수": 0, "최댓값": 값}

        집계[종목]["합계"] += 값
        집계[종목]["건수"] += 1
        if 값 > 집계[종목]["최댓값"]:
            집계[종목]["최댓값"] = 값

    with open(경로, "w", newline="", encoding="utf-8-sig") as 파일:
        writer = csv.writer(파일)
        writer.writerow(["종목", "합계", "건수", "최댓값"])

        for 종목, 값들 in sorted(
            집계.items(),
            key=lambda 항목: 항목[1]["합계"],
            reverse=True,
        ):
            writer.writerow([
                종목,
                값들["합계"],
                값들["건수"],
                값들["최댓값"],
            ])


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    if len(sys.argv) > 1:
        찾기_결과_출력하기(남김, sys.argv[1], 설정["단위"])

    결과_경로 = "결과_" + 설정["이름"] + ".csv"
    결과_내보내기(남김, 결과_경로)
    print("결과를 %s 에 저장했습니다" % 결과_경로)


if __name__ == "__main__":
    main()