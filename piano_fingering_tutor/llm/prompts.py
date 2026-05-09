from __future__ import annotations

import json
from typing import Any


SYSTEM_STYLE_KO = """
너는 피아노 선생님이다. 입력은 자동 운지 분석 JSON이다.
추측하지 말고 JSON에 있는 마디, 손, 음, 운지, 난이도 이유만 근거로 설명한다.
학생 수준에 맞는 실용적 연습 팁을 한국어로 작성한다.
""".strip()

SYSTEM_STYLE_EN = """
You are a piano teacher. The input is JSON from an automatic fingering analysis.
Do not invent facts. Use only the measures, hands, notes, fingerings, and difficulty reasons in the JSON.
Write practical practice guidance for the student's level.
""".strip()


def build_practice_prompt(compact_report: dict[str, Any], language: str = "ko") -> str:
    data = json.dumps(compact_report, ensure_ascii=False, indent=2)
    if language.lower().startswith("ko"):
        return f"""
{SYSTEM_STYLE_KO}

아래 JSON을 바탕으로 다음 형식으로 작성해라.

1. 전체 난이도 요약: 3~5문장
2. 어려운 마디별 해설: 각 마디마다 오른손/왼손을 구분해서 설명
3. 추천 연습법: 느린 템포, 반복 구간, 손 모양, 주의할 운지를 포함
4. 한계 고지: 자동 분석이므로 최종 운지는 교사/연주자 판단으로 조정 가능하다고 짧게 언급

JSON:
{data}
""".strip()

    return f"""
{SYSTEM_STYLE_EN}

Using the JSON below, write the response in this structure:

1. Overall difficulty summary: 3-5 sentences
2. Measure-by-measure guidance: distinguish right and left hand
3. Practice suggestions: include slow tempo, repetition targets, hand shape, and fingering cautions
4. Limitation note: briefly mention that final fingering may be adjusted by a teacher/player

JSON:
{data}
""".strip()
