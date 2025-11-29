from docplex.mp.model import Model

# =========================
# 1. 모델 및 인덱스 정의
# =========================
model = Model(name="hospital_ip_model")

# 인덱스 집합
I = range(1, 6)  # 진료 과목: 1 외과, 2 내과, 3 산부인과, 4 소아청소년과, 5 이비인후과
J = range(1, 3)  # 환자 유형: 1 중환자, 2 일반환자
K = range(1, 3)  # 성별: 1 남성, 2 여성
L = range(1, 6)  # 나이대: 1 유아, 2 청소년, 3 청년, 4 중년, 5 노년
M = range(1, 4)  # 내원 시간대: 1 day, 2 eve, 3 night

# 모든 인덱스 조합
all_indices = [(i, j, k, l, m) for i in I for j in J for k in K for l in L for m in M]
print(f"생성된 인덱스 튜플의 총 개수: {len(all_indices)}개")

# 결정변수 x[i,j,k,l,m] : 해당 유형 환자 수 (정수, 비음수)
x = model.integer_var_dict(keys=all_indices, name="x")


# =========================
# 2. 간호 인력 제약
# =========================

# 중환자/일반환자별 필요 간호 시간 (예: j=1 중환자, j=2 일반환자)
need_time = {1: 2, 2: 4}  # 예시값 (시간 단위)

# 병동별 간호사 수 (index 0은 dummy)
# 병동 1: 외과, 2: 내과, 3: 산부+소아+이비인후 복합병동
day_nurse =   [0, 31, 43, 26]
eve_nurse =   [0, 23, 32, 19]
night_nurse = [0, 15, 22, 13]

day_nurse_worktime = 8
eve_nurse_worktime = 8
night_nurse_worktime = 11

# m=1,2,3: 각각 day, eve, night
nurse = [0, day_nurse, eve_nurse, night_nurse]
nurse_worktime = [0, day_nurse_worktime, eve_nurse_worktime, night_nurse_worktime]

# 진료과 i별, 시간대 m별 간호시간 제약
for i in I:
    for m in M:
        if i in [1, 2]:
            p_idx = i  # 1: 외과, 2: 내과
        else:
            p_idx = 3  # 3,4,5: 복합병동 (산부인과, 소아청소년과, 이비인후과)

        required_time = model.sum(
            need_time[j] * x[i, j, k, l, m]
            for j in J for k in K for l in L
        )
        available_time = nurse[m][p_idx] * nurse_worktime[m]

        model.add_constraint(
            required_time <= available_time,
            ctname=f"nurse_cap_i{i}_m{m}"
        )


# =========================
# 3. 병상 제약
# =========================

# 중환자실 병상 수
icu_beds = 30

# 전체 중환자 수 (j=1)
icu_patient = model.sum(
    x[i, 1, k, l, m] for i in I for k in K for l in L for m in M
)
model.add_constraint(icu_patient <= icu_beds, ctname="icu_beds_cap")

# 병동별 남/녀 병상 수 (index 0 dummy)
i_split_male_beds   = [0, 78, 81, 0, 19, 9]
i_split_female_beds = [0, 52, 67, 37, 18, 9]

for i in I:
    # 남성 병상 제약 (k=1)
    model.add_constraint(
        model.sum(x[i, j, 1, l, m]
                  for j in J for l in L for m in M)
        <= i_split_male_beds[i],
        ctname=f"beds_male_i{i}"
    )
    # 여성 병상 제약 (k=2)
    model.add_constraint(
        model.sum(x[i, j, 2, l, m]
                  for j in J for l in L for m in M)
        <= i_split_female_beds[i],
        ctname=f"beds_female_i{i}"
    )


# =========================
# 4. 의사(진료시간) 제약
# =========================

# 진료과별 의사 수 (index 0 dummy)
doctor = [0, 5, 9, 3, 3, 2]

doctor_worktime = 8           # 1일 근무시간 (h)
patient_treatment_avg_time = 0.25  # 환자 1명당 평균 진료시간 (h)

for i in I:
    model.add_constraint(
        model.sum(patient_treatment_avg_time * x[i, j, k, l, m]
                  for j in J for k in K for l in L for m in M)
        <= doctor[i] * doctor_worktime,
        ctname=f"doctor_cap_i{i}"
    )


# =========================
# 5. 진료과별 최소 환자 수 제약
# =========================

for i in I:
    model.add_constraint(
        model.sum(x[i, j, k, l, m]
                  for j in J for k in K for l in L for m in M)
        >= 10,  # 각 과별 최소 10명 이상
        ctname=f"dept_min_pat_i{i}"
    )


# =========================
# 6. 각 유형별 최대 상한 (X <= D_max)
# =========================

D_max = 50  # 유형별 최대 환자 수 상한

for i in I:
    for j in J:
        for k in K:
            for l in L:
                for m in M:
                    model.add_constraint(
                        x[i, j, k, l, m] <= D_max,
                        ctname=f"max_pat_{i}_{j}_{k}_{l}_{m}"
                    )


# =========================
# 7. 특수 논리 제약
# =========================

# (1) 산부인과(i=3)는 전부 여성만 (k=2), 남성(k=1)은 0명
for j in J:
    for l in L:
        for m in M:
            model.add_constraint(
                x[3, j, 1, l, m] == 0,
                ctname=f"ob_male_zero_j{j}_l{l}_m{m}"
            )

# (2) 소아청소년과(i=4)는 유아/청소년만 (l=1,2), l>=3은 0명
for j in J:
    for k in K:
        for l in range(3, 6):  # 청년, 중년, 노년
            for m in M:
                model.add_constraint(
                    x[4, j, k, l, m] == 0,
                    ctname=f"ped_adult_zero_j{j}_k{k}_l{l}_m{m}"
                )

# (3) 중환자 남/녀 수 동일 (성별 균형)
total_male_icu = model.sum(
    x[i, 1, 1, l, m]  # j=1, k=1
    for i in I for l in L for m in M
)
total_female_icu = model.sum(
    x[i, 1, 2, l, m]  # j=1, k=2
    for i in I for l in L for m in M
)
model.add_constraint(
    total_male_icu == total_female_icu,
    ctname="C_ICU_Gender_Fairness"
)

# (4) 나이대별 최소 하한선 (각 l에 대해 최소 age_lower_bound명 이상)
age_lower_bound = 10

for l in L:
    model.add_constraint(
        model.sum(x[i, j, k, l, m] for i in I for j in J for k in K for m in M)
        >= age_lower_bound,
        ctname=f"age_min_l{l}"
    )


# =========================
# 8. 위험도 기반 목적함수 (Maximize)
# =========================

# 위험도 가중치 (index 0 dummy)
I_risk = [0, 5, 4, 4, 3, 2]   # 진료과 i
J_risk = [0, 35, 2]           # 환자 유형 j (중환자/일반)
K_risk = [0, 1, 1]            # 성별 k
L_risk = [0, 4, 2, 2, 3, 4]   # 나이대 l
M_risk = [0, 2, 2, 3]         # 시간대 m

patient_condition = model.sum(
    I_risk[i] * J_risk[j] * K_risk[k] * L_risk[l] * M_risk[m] * x[i, j, k, l, m]
    for i in I for j in J for k in K for l in L for m in M
)

model.maximize(patient_condition)


# =========================
# 9. 최적해 계산 및 결과 출력
# =========================

solution = model.solve()

if not solution:
    print("최적해를 찾지 못했습니다.")
    # 필요시 상태 확인: print(model.get_solve_status())
else:
    print("최적해가 성공적으로 발견되었습니다.")

    # 목적 함수 값
    objective_value = solution.get_objective_value()
    print(f"\n최종 목적 함수 값: {objective_value:.2f}")

    # x >= 1인 경우만 출력
    print("\n--- 최적 할당 결과 (x >= 1인 경우) ---")

    patient_sum = 0
    cnt = 0
    woman_patient = 0
    man_patient = 0

    for key, var in x.items():
        value = solution.get_value(var)

        if value >= 1:
            i, j, k, l, m = key
            value_int = int(round(value))
            print(f"x[{i}, {j}, {k}, {l}, {m}] = {value_int}명 할당")

            patient_sum += value_int
            cnt += 1

            if k == 1:
                man_patient += value_int
            else:
                woman_patient += value_int

    print("\n총 받는 환자 수:", patient_sum, "명")
    print("여성 환자 수:", woman_patient, "명")
    print("남성 환자 수:", man_patient, "명")
    print("환자 유형 수:", cnt, "개")
