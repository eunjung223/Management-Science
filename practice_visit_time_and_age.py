from docplex.mp.model import Model

# 모델생성
model = Model(name="hospital_ip_model")

# 인덱스 i, j, k, l, m 집합 정의
I = range(1, 6)  # 진료 과목 5개 -> 순서대로 외과, 내과, 산부인과, 소아청소년과, 이비인후과
J = range(1, 3)  # 중환자/일반환자
K = range(1, 3)  # 성별
L = range(1, 6)  # 나이대(유아, 청소년, 청년, 중년, 노년)
M = range(1, 4)  # 들어온 시간대 (day, eve, night)

# 모든 인덱스의 조합 (i, j, k, l, m)으로 구성된 튜플을 생성
all_indices = [(i, j, k, l, m) for i in I for j in J for k in K for l in L for m in M]

print(f"생성된 인덱스 튜플의 총 개수: {len(all_indices)}개")

# x는 딕셔너리 key : 각 인덱스(i, j, k, l, m) 튜플, value : 결정변수 객체 -> integer 정수조건
model.x = model.integer_var_dict(keys=all_indices, name="x")
# 코드 추가
x = model.x

# ==============================
# 1. 간호사(shift별) 제약
# ==============================

# 중환자, 일반환자별 필요한 간호시간 (예시)
need_time = {1: 2, 2: 4}

day_nurse = 99
day_nurse_worktime = 8

eve_nurse = 74
eve_nurse_worktime = 8

night_nurse = 50
night_nurse_worktime = 11

nurse = [0, day_nurse, eve_nurse, night_nurse]
nurse_worktime = [0, day_nurse_worktime, eve_nurse_worktime, night_nurse_worktime]

# m = 1, 2, 3일 때가 각각 day, eve, night에 대한 식
for m in range(1, 4):
    model.add_constraint(
        model.sum(need_time[j] * x[i, j, k, l, m]
                  for i in I for j in J for k in K for l in L)
        <= nurse[m] * nurse_worktime[m]
    )

# ==============================
# 2. 진료과별 의사 시간 제약
# ==============================

doctor_work_time = 8   # 의사 근무시간 (예시)

# 2-1. 외과 (i = 1)
doctor_number_surgeon = 5       # 외과 의사 수 (예시)
visit_time_per_patient_surgeon = 0.5      # 외과 환자 1명당 진료시간(예시)

doctor_subject_surgeon = model.sum(
    visit_time_per_patient_surgeon * x[1, j, k, l, m]
    for j in J for k in K for l in L for m in M
)

model.add_constraint(
    doctor_subject_surgeon <= doctor_number_surgeon * doctor_work_time,
    ctname="doctor_cap_surgery"
)

# 2-2. 내과 (i = 2)
doctor_number_internal = 9        # 내과 의사 수 (예시)
visit_time_per_patient_internal = 0.5  # 내과 환자 1명당 진료시간(예시)

doctor_subject_internal = model.sum(
    visit_time_per_patient_internal * x[2, j, k, l, m]
    for j in J for k in K for l in L for m in M
)

model.add_constraint(
    doctor_subject_internal <= doctor_number_internal * doctor_work_time,
    ctname="doctor_cap_internal"
)

# 2-3. 산부인과 (i = 3)
doctor_number_obgyn = 3               # 산부인과 의사 수 (예시)
visit_time_per_patient_obgyn = 0.25   # 산부인과 환자 1명당 진료시간(예시)

doctor_subject_obgyn = model.sum(
    visit_time_per_patient_obgyn * x[3, j, k, l, m]
    for j in J for k in K for l in L for m in M
)

model.add_constraint(
    doctor_subject_obgyn <= doctor_number_obgyn * doctor_work_time,
    ctname="doctor_cap_obgyn"
)

# 2-4. 소아청소년과 (i = 4)
doctor_number_pediatrics = 3              # 소아청소년과 의사 수 (예시)
visit_time_per_patient_pediatrics = 0.15  # 소아청소년과 환자 1명당 진료시간(예시)

doctor_subject_pediatrics = model.sum(
    visit_time_per_patient_pediatrics * x[4, j, k, l, m]
    for j in J for k in K for l in L for m in M
)

model.add_constraint(
    doctor_subject_pediatrics <= doctor_number_pediatrics * doctor_work_time,
    ctname="doctor_cap_pediatrics"
)

# 2-5. 이비인후과 (i = 5)
doctor_number_ent = 2                # 이비인후과 의사 수 (예시)
visit_time_per_patient_ent = 0.10    # 이비인후과 환자 1명당 진료시간(예시)

doctor_subject_ent = model.sum(
    visit_time_per_patient_ent * x[5, j, k, l, m]
    for j in J for k in K for l in L for m in M
)

model.add_constraint(
    doctor_subject_ent <= doctor_number_ent * doctor_work_time,
    ctname="doctor_cap_ent"
)

'''
# (참고용) 진료과별 동일 평균 진료시간으로 묶는 버전
doctor = [0, 5, 9, 3, 3, 2]
doctor_worktime = 8
patient_treatment_avg_time = 0.25

for i in range(1, 6):
    model.add_constraint(
        model.sum(patient_treatment_avg_time * x[i, j, k, l, m]
                  for j in J for k in K for l in L for m in M)
        <= doctor[i] * doctor_worktime
    )
'''

# ==============================
# 3. 병상 수 제약
# ==============================

icu_beds = 30
female_ward_beds = 183
male_ward_beds = 187

# 중환자실 병상 (j=1)
icu_patient = model.sum(x[i, 1, k, l, m] for i in I for k in K for l in L for m in M)

# 일반 병동 병상 (j=2, k=1: 남성, k=2: 여성)
total_female_patient = model.sum(x[i, 2, 2, l, m] for i in I for l in L for m in M)
total_male_patient = model.sum(x[i, 2, 1, l, m] for i in I for l in L for m in M)

model.add_constraints(
    [icu_patient <= icu_beds,
     total_female_patient <= female_ward_beds,
     total_male_patient <= male_ward_beds]
)

# ==============================
# 4. 진료과별 최소 환자 수 제약
# ==============================

# 모든 i에 대해 최소 할당을 강제 (각 과 최소 10명)
for i in I:
    model.add_constraint(
        model.sum(x[i, j, k, l, m] for j in J for k in K for l in L for m in M) >= 10
    )

# ==============================
# 5. 환자유형별 최대 상한 (x <= D)
# ==============================

D = 50  # 모든 유형에 공통 적용되는 최대 수요 상한 (예시)

for i in I:
    for j in J:
        for k in K:
            for l in L:
                for m in M:
                    model.add_constraint(
                        x[i, j, k, l, m] <= D
                    )

# ==============================
# 6. 진료과 논리 제약 (산부인과/소아과)
# ==============================

# 6-1. 산부인과 환자는 모두 여성 (i=3, k=1인 경우는 0)
ob_patient_all_womman_constraints = [
    x[3, j, 1, l, m] == 0
    for j in J for l in L for m in M
]
model.add(ob_patient_all_womman_constraints)

# 6-2. 소아청소년과 환자는 유아/청소년만 (i=4, l=3~5는 0)
child_patient_all_child_constraint = [
    x[4, j, k, l, m] == 0
    for j in J for k in K for l in range(3, 6) for m in M
]
model.add(child_patient_all_child_constraint)

# ==============================
# 7. ICU 남녀 수 동일 제약
# ==============================

# 7-1. 남성 중환자 총합 (j=1, k=1)
total_male_icu = model.sum(
    x[i, 1, 1, l, m]
    for i in I
    for l in L
    for m in M
)

# 7-2. 여성 중환자 총합 (j=1, k=2)
total_female_icu = model.sum(
    x[i, 1, 2, l, m]
    for i in I
    for l in L
    for m in M
)

model.add_constraint(
    total_male_icu == total_female_icu,
    ctname="C_ICU_Gender_Fairness"
)


# 8. [추가] 나이대별 최소 하한선 제약 
#    - 각 나이대 l에 대해 최소 age_lower_bound 명 이상 배정
#    - 소아/노년층으로만 쏠리거나, 특정 나이대가 0명이 되는 것 방지한다.

age_lower_bound = 10  # 나이대별 최소 환자 수 하한 (예시: 10명, 필요시 조정)

for l in L:
    model.add_constraint(
        model.sum(x[i, j, k, l, m] for i in I for j in J for k in K for m in M)
        >= age_lower_bound,
        ctname=f"age_min_l{l}"
    )

# ==============================
# 9. 위험도 가중치 및 목적함수
# ==============================

# 인덱스와 각 항목 맞추기 위해 인덱스 0자리에 0추가
# i : 진료과목
I_risk = [0, 5, 4, 4, 3, 2]
# j : 중환자, 일반환자
J_risk = [0, 35, 2]
# k : 성별 (남성, 여성)
K_risk = [0, 1, 1]
# L : 나이대
L_risk = [0, 4, 2, 2, 3, 4]
# M : day, eve, night
M_risk = [0, 2, 2, 3]

# 위험도 총합 최대화
patient_condition = model.sum(
    I_risk[i] * J_risk[j] * K_risk[k] * L_risk[l] * M_risk[m] * x[i, j, k, l, m]
    for i in I for j in J for k in K for l in L for m in M
)

model.maximize(patient_condition)

# ==============================
# 10. 풀이 및 결과 출력
# ==============================

solution = model.solve()

if solution:
    print("최적해가 성공적으로 발견되었습니다.")
else:
    print("최적해를 찾지 못했습니다.")
    # print(model.get_solve_status())

# maximize 위험도 값 출력
objective_value = solution.get_objective_value()
print(f"\n최종 목적 함수 값: {objective_value:.2f}")

# 결정 변수 값 모두 출력 (>=0)
print("\n--- 최적 할당 결과 (x 변수) ---")
for key in x.keys():
    value = solution.get_value(x[key])
    if value >= 0:
        i, j, k, l, m = key
        print(f"x[{i}, {j}, {k}, {l}, {m}] = {int(value)}명 할당")

# 1 이상인 경우만 출력 + 요약 통계
print("\n 1이상인 경우의 결정변수 출력")

patient_sum = 0
cnt = 0
woman_patient = 0
man_patient = 0

for key in x.keys():
    value = solution.get_value(x[key])

    if value >= 1:
        i, j, k, l, m = key
        print(f"x[{i}, {j}, {k}, {l}, {m}] = {int(value)}명 할당")
        patient_sum += int(value)
        cnt += 1
        if k == 1:
            man_patient += int(value)
        else:
            woman_patient += int(value)

print("\n총 받는 환자 수 출력")
print(patient_sum, "명")

print("\n여성, 남성 환자 수 출력")
print("여성 환자 수 : ", woman_patient, "명")
print("남성 환자 수 : ", man_patient, "명")

print("\n환자 종류")
print(cnt, "개")
