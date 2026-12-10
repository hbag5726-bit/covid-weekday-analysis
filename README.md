# 2022년 한·일 코로나19 신고 확진의 주간 리듬

한국과 일본의 일별 신고 확진 자료에서 6·7·8일 중심 이동평균의 요일 편차를 비교한다. 같은 기간의 후행 이동평균, 주 단위 블록 부트스트랩, 일본의 신고 체계 변경 전후 및 0 기록 점검을 포함한다.

## 재현

Python 3.10 이상에서 저장소 폴더를 연 뒤 아래 순서로 실행한다.

```sh
python -m pip install -r requirements.txt
python analyze.py
python verify_outputs.py
python check_profiles.py
```

- `analyze.py`: 요일 편차, 이론 예측, 부트스트랩, 0 기록 점검 결과를 `results/`에 저장한다.
- `verify_outputs.py`: pandas 결과를 별도 산술 코드로 검산한다.
- `check_profiles.py`: 중심 8일과 3일 앞당긴 후행 8일이 일치하는지 검증하고 두 나라 그래프를 만든다. 그래프의 한글에는 Noto Sans CJK KR, 맑은 고딕 등 한글 글꼴이 필요하다.
- 보고서 표 3의 원본 편차는 `results/period_comparison.csv`의 일본(`Japan`) 행 중 `H1`, `H2`, `H2 Pre Sep 26`, `From Sep 26`의 `raw` 열에서 확인할 수 있다.

## 자료와 해석

`owid_input_2countries.csv`는 [Our World in Data의 COVID-19 compact 공개 데이터](https://docs.owid.io/projects/etl/api/covid/#download-data) 2026-12-05 스냅샷에서 국가, 날짜, 인구 100만 명당 신규 확진 열만 추린 것이다. 신고일 자료이므로 실제 감염 시점이나 제도 변경의 인과효과를 추정한 분석은 아니다.
