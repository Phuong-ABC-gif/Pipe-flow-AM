import streamlit as st
import math

st.set_page_config(page_title="Tính Thủy Lực Đường Ống", page_icon="🔧", layout="centered")

st.title("🔧 Tính Vận Tốc & Tổn Thất Áp Suất Đường Ống")
st.caption("Phương pháp Darcy-Weisbach + Colebrook-White | Anh Minh Tech")

# ─── Pipe schedule tables ───────────────────────────────────────────────────
SCH10 = {
    15: (21.3, 1.65), 20: (26.9, 1.65), 25: (33.7, 2.0), 32: (42.4, 2.0),
    40: (48.3, 2.0),  50: (60.3, 2.77), 65: (76.1, 2.77), 80: (88.9, 3.05),
    100: (114.3, 3.05), 125: (141.3, 3.4), 150: (168.3, 3.4),
    200: (219.1, 3.76), 250: (273.1, 4.19), 300: (323.9, 4.57),
}
SCH40 = {
    15: (21.3, 2.77), 20: (26.9, 2.87), 25: (33.7, 3.38), 32: (42.4, 3.56),
    40: (48.3, 3.68), 50: (60.3, 3.91), 65: (76.1, 5.16), 80: (88.9, 5.49),
    100: (114.3, 6.02), 125: (141.3, 6.55), 150: (168.3, 7.11),
    200: (219.1, 8.18), 250: (273.1, 9.27), 300: (323.9, 10.31),
}
DN_LIST = [15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300]

ROUGHNESS = {
    "Thép carbon (CS) — 0.046 mm": 0.046,
    "Thép mạ kẽm — 0.046 mm": 0.046,
    "Thép không gỉ (SS) — 0.015 mm": 0.015,
    "Đồng / Nhôm — 0.0015 mm": 0.0015,
    "Thủy tinh / Nhựa PVC — 0.0 mm": 0.0,
    "Nhập tay…": None,
}


# ─── Hydraulic functions ────────────────────────────────────────────────────
def colebrook(Re, eps_D):
    f = 0.02
    for _ in range(60):
        rhs = -2 * math.log10(eps_D / 3.7 + 2.51 / (Re * math.sqrt(f)))
        f_new = 1 / rhs ** 2
        if abs(f_new - f) < 1e-9:
            return f_new
        f = f_new
    return f


def friction_factor(Re, eps_D):
    if Re < 2300:
        return 64 / Re
    if Re < 4000:
        f_lam = 64 / Re
        f_turb = colebrook(4000, eps_D)
        t = (Re - 2300) / 1700
        return f_lam * (1 - t) + f_turb * t
    return colebrook(Re, eps_D)


def regime_label(Re):
    if Re < 2300:
        return "🟢 Chảy tầng (Laminar)"
    if Re < 4000:
        return "🟡 Chuyển tiếp"
    return "🔴 Chảy rối (Turbulent)"


# ─── Sidebar — pipe geometry ─────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Đường ống")

    std = st.selectbox(
        "Tiêu chuẩn / chế độ nhập",
        ["SCH 10", "SCH 40", "Nhập tay kích thước"],
    )

    if std in ("SCH 10", "SCH 40"):
        dn = st.selectbox("DN (mm)", DN_LIST, index=DN_LIST.index(50))
        tbl = SCH10 if std == "SCH 10" else SCH40
        od, wt = tbl[dn]
        id_mm = od - 2 * wt
        st.info(f"OD = {od} mm | Wall = {wt} mm | **ID = {id_mm:.2f} mm**")
    else:
        od = st.number_input("Đường kính ngoài OD (mm)", value=60.3, step=0.1)
        wt = st.number_input("Chiều dày thành (mm)", value=2.77, step=0.01)
        id_mm = od - 2 * wt
        st.info(f"ID tính được = **{id_mm:.2f} mm**")

    L = st.number_input("Chiều dài đường ống (m)", value=50.0, step=1.0, min_value=0.1)

    st.divider()
    st.subheader("📐 Cao độ")
    dZ = st.number_input(
        "Chênh lệch cao độ Δz (m)",
        value=0.0, step=0.5,
        help="Δz = z_ra − z_vào. Dương (+) = dòng chảy lên cao, Âm (−) = dòng chảy xuống thấp."
    )
    st.caption("ΔP_cao độ = ρ·g·Δz (chất lỏng) | bỏ qua cho khí áp thấp")

    rough_key = st.selectbox("Độ nhám vật liệu", list(ROUGHNESS.keys()))
    if ROUGHNESS[rough_key] is None:
        eps_mm = st.number_input("Độ nhám ε (mm)", value=0.046, step=0.001, format="%.4f")
    else:
        eps_mm = ROUGHNESS[rough_key]

    D = id_mm / 1000
    eps_D = eps_mm / 1000 / D if D > 0 else 0

# ─── Main — fluid mode tabs ──────────────────────────────────────────────────
tab_liq, tab_gas = st.tabs(["💧 Chất lỏng", "💨 Chất khí"])

# ── Liquid ────────────────────────────────────────────────────────────────────
with tab_liq:
    st.subheader("Thông số chất lỏng")
    c1, c2, c3 = st.columns(3)
    Q_m3h = c1.number_input("Lưu lượng (m³/h)", value=10.0, step=0.5, min_value=0.001, key="q_liq")
    rho = c2.number_input("Khối lượng riêng ρ (kg/m³)", value=1000.0, step=1.0, key="rho_liq")
    nu = c3.number_input("Độ nhớt động học ν (mm²/s)", value=1.0, step=0.01, min_value=0.001, key="nu_liq")

    FITTINGS = {
        "Co 90° (elbow tiêu chuẩn)":      0.9,
        "Co 90° long radius":              0.6,
        "Co 45°":                          0.4,
        "Tê thẳng (flow through run)":     0.3,
        "Tê rẽ nhánh (flow through branch)": 1.5,
        "Van cổng (gate valve) mở hoàn toàn": 0.15,
        "Van bi (ball valve) mở hoàn toàn": 0.1,
        "Van bướm (butterfly valve)":      0.6,
        "Van cầu (globe valve)":           6.0,
        "Van một chiều swing (swing check valve)": 2.0,
        "Van một chiều lift (lift check valve)":   10.0,
        "Van màng (diaphragm valve)":      2.3,
        "Van giảm áp (pressure reducing valve)":   4.0,
        "Đầu vào sắc cạnh (sharp entry)":  0.5,
        "Đầu vào bo tròn (rounded entry)": 0.1,
        "Đầu ra (exit loss)":              1.0,
        "Thu hẹp đột ngột (sudden contraction)": 0.5,
        "Mở rộng đột ngột (sudden expansion)":  1.0,
    }
    fit_qty = {}
    with st.expander("🔩 Co cục bộ — bấm để nhập số lượng fitting", expanded=False):
        fit_cols = st.columns(3)
        for i, (name, k) in enumerate(FITTINGS.items()):
            col = fit_cols[i % 3]
            fit_qty[name] = col.number_input(
                f"{name} (ξ={k})", value=0, min_value=0, step=1,
                key=f"fit_liq_{i}"
            )
        ksum_extra = st.number_input("Σξ bổ sung (fitting khác)", value=0.0, step=0.1, key="kextra_liq")
    Ksum = sum(FITTINGS[n] * q for n, q in fit_qty.items()) + ksum_extra
    st.info(f"**Tổng Σξ = {Ksum:.2f}**")

    if st.button("▶ Tính toán", key="calc_liq", use_container_width=True, type="primary"):
        A = math.pi * D ** 2 / 4
        v = (Q_m3h / 3600) / A
        mu_dyn = nu * 1e-6 * rho
        Re = rho * v * D / mu_dyn
        f = friction_factor(Re, eps_D)
        dP_f   = f * (L / D) * 0.5 * rho * v ** 2
        dP_loc = Ksum * 0.5 * rho * v ** 2
        dP_elev = rho * 9.81 * dZ          # dương = bơm phải thắng trọng lực
        dP_total = dP_f + dP_loc + dP_elev
        m_col_fric = (dP_f + dP_loc) / (rho * 9.81)
        m_col_total = dP_total / (rho * 9.81)

        st.divider()
        st.markdown("### 📊 Kết quả")
        r1, r2, r3 = st.columns(3)
        r1.metric("Vận tốc", f"{v:.3f} m/s")
        r2.metric("Reynolds", f"{Re:,.0f}")
        r3.metric("Chế độ dòng", regime_label(Re))

        st.markdown("**Phân tích tổn thất áp suất**")
        r4, r5, r6 = st.columns(3)
        r4.metric("Tổn thất ma sát", f"{dP_f/1000:.3f} kPa",
                  f"{dP_f/(rho*9.81):.3f} m")
        r5.metric("Tổn thất cục bộ", f"{dP_loc/1000:.3f} kPa",
                  f"{dP_loc/(rho*9.81):.3f} m")
        elev_sign = "▲ Lên cao" if dZ > 0 else ("▼ Xuống thấp" if dZ < 0 else "─ Ngang bằng")
        r6.metric(f"Cao độ ({elev_sign})", f"{dP_elev/1000:.3f} kPa",
                  f"Δz = {dZ:+.2f} m")

        st.markdown("**Tổng cộng (ma sát + cục bộ + cao độ)**")
        t1, t2, t3 = st.columns(3)
        t1.metric("Tổng ΔP", f"{dP_total/1000:.3f} kPa")
        t2.metric("Tổng (m cột lỏng)", f"{m_col_total:.3f} m")
        t3.metric("Hệ số ma sát f", f"{f:.5f}")

        if v > 3:
            st.warning(f"⚠️ Vận tốc {v:.2f} m/s vượt khuyến nghị < 3 m/s cho chất lỏng.")

        with st.expander("📋 Chi tiết tính toán"):
            st.write(f"- ID = {id_mm:.2f} mm | D = {D*1000:.2f} mm")
            st.write(f"- Diện tích tiết diện A = {A*1e4:.4f} cm²")
            st.write(f"- Lưu lượng = {Q_m3h/3600:.6f} m³/s")
            st.write(f"- Độ nhám tương đối ε/D = {eps_D:.6f}")
            st.write(f"- Hệ số ma sát Darcy f = {f:.6f}")
            st.write(f"- ΔP ma sát = f·(L/D)·ρv²/2 = {dP_f:.2f} Pa = {dP_f/(rho*9.81):.3f} m")
            st.write(f"- ΔP cục bộ = Σξ·ρv²/2 = {dP_loc:.2f} Pa = {dP_loc/(rho*9.81):.3f} m")
            st.write(f"- ΔP cao độ = ρ·g·Δz = {rho:.1f}×9.81×{dZ} = {dP_elev:.2f} Pa = {dZ:+.3f} m")
            st.write(f"- **Tổng ΔP = {dP_total:.2f} Pa = {dP_total/1000:.3f} kPa = {m_col_total:.3f} m cột lỏng**")

# ── Gas ───────────────────────────────────────────────────────────────────────
with tab_gas:
    st.subheader("Thông số chất khí")
    g1, g2, g3 = st.columns(3)
    Qn = g1.number_input("Lưu lượng chuẩn (Nm³/h)", value=100.0, step=5.0, min_value=0.001,
                          help="Điều kiện chuẩn: 0°C, 101.325 kPa")
    P_barg = g2.number_input("Áp suất làm việc (bar g)", value=6.0, step=0.5,
                              help="Áp suất tương đối so với khí quyển")
    T_C = g3.number_input("Nhiệt độ làm việc (°C)", value=25.0, step=1.0)

    g4, g5 = st.columns(2)
    M = g4.number_input("Khối lượng mol M (g/mol)", value=29.0, step=0.5,
                         help="Không khí=29, N₂=28, CO₂=44, O₂=32, CH₄=16, NH₃=17")
    mu_uPas = g2.number_input("Độ nhớt động lực μ (μPa·s)", value=18.5, step=0.1,
                               help="Không khí 25°C ≈ 18.5 μPa·s")

    fit_qty_g = {}
    with st.expander("🔩 Co cục bộ — bấm để nhập số lượng fitting", expanded=False):
        fit_cols_g = st.columns(3)
        for i, (name, k) in enumerate(FITTINGS.items()):
            col = fit_cols_g[i % 3]
            fit_qty_g[name] = col.number_input(
                f"{name} (ξ={k})", value=0, min_value=0, step=1,
                key=f"fit_gas_{i}"
            )
        ksum_extra_g = st.number_input("Σξ bổ sung (fitting khác)", value=0.0, step=0.1, key="kextra_gas")
    Ksum_g = sum(FITTINGS[n] * q for n, q in fit_qty_g.items()) + ksum_extra_g
    st.info(f"**Tổng Σξ = {Ksum_g:.2f}**")

    if st.button("▶ Tính toán", key="calc_gas", use_container_width=True, type="primary"):
        T = T_C + 273.15
        P_abs = (P_barg + 1.01325) * 1e5  # Pa
        R = 8314  # J/(kmol·K)
        rho_g = P_abs * M / (R * T)  # kg/m³
        # Convert Nm³/h (0°C, 101325 Pa) to actual m³/h
        Qact = Qn * (273.15 / T) * (101325 / P_abs)
        A = math.pi * D ** 2 / 4
        v = (Qact / 3600) / A
        mu_dyn = mu_uPas * 1e-6  # Pa·s
        Re = rho_g * v * D / mu_dyn
        f = friction_factor(Re, eps_D)
        dP_f = f * (L / D) * 0.5 * rho_g * v ** 2
        dP_loc = Ksum_g * 0.5 * rho_g * v ** 2
        dP_total = dP_f + dP_loc
        dP_pct = dP_total / P_abs * 100

        st.divider()
        st.markdown("### 📊 Kết quả")
        r1, r2, r3 = st.columns(3)
        r1.metric("Khối lượng riêng thực", f"{rho_g:.3f} kg/m³")
        r2.metric("Lưu lượng thực tế", f"{Qact:.2f} m³/h")
        r3.metric("Vận tốc", f"{v:.3f} m/s")

        r4, r5, r6 = st.columns(3)
        r4.metric("Reynolds", f"{Re:,.0f}")
        r5.metric("Chế độ dòng", regime_label(Re))
        r6.metric("Hệ số ma sát f", f"{f:.5f}")

        r7, r8, r9 = st.columns(3)
        r7.metric("Tổn thất ma sát", f"{dP_f/1000:.3f} kPa")
        r8.metric("Tổn thất cục bộ", f"{dP_loc/1000:.3f} kPa")
        r9.metric("Tổng tổn thất", f"{dP_total/1000:.3f} kPa")

        r10, r11 = st.columns(2)
        r10.metric("Tổng tổn thất (bar)", f"{dP_total/1e5:.5f} bar")
        r11.metric("% so với P tuyệt đối", f"{dP_pct:.2f} %")

        if dZ != 0:
            st.info(f"ℹ️ Cao độ Δz = {dZ:+.2f} m — tổn thất cao độ cho khí ({rho_g:.3f} kg/m³) "
                    f"= {rho_g*9.81*dZ:.2f} Pa ≈ không đáng kể, bỏ qua trong kết quả.")

        if dP_pct > 10:
            st.error(
                f"⛔ Tổn thất {dP_pct:.1f}% > 10% áp suất tuyệt đối — kết quả chỉ gần đúng. "
                "Cần dùng phương trình khí nén được (compressible flow)."
            )
        if v > 30:
            st.warning(f"⚠️ Vận tốc {v:.1f} m/s cao cho khí (khuyến nghị < 30 m/s).")

        with st.expander("📋 Chi tiết tính toán"):
            st.write(f"- ID = {id_mm:.2f} mm | D = {D*1000:.2f} mm")
            st.write(f"- Áp suất tuyệt đối P = {P_abs/1e5:.4f} bar = {P_abs:.0f} Pa")
            st.write(f"- Nhiệt độ tuyệt đối T = {T:.2f} K")
            st.write(f"- Khối lượng riêng ρ = PM/(RT) = {rho_g:.4f} kg/m³")
            st.write(f"- Lưu lượng thực Qact = {Qact:.4f} m³/h = {Qact/3600:.6f} m³/s")
            st.write(f"- Diện tích tiết diện A = {A*1e4:.4f} cm²")
            st.write(f"- Độ nhám tương đối ε/D = {eps_D:.6f}")
            st.write(f"- Hệ số ma sát Darcy f = {f:.6f}")
            st.write(f"- Tổn thất ma sát = {dP_f:.2f} Pa")
            st.write(f"- Tổn thất cục bộ = {dP_loc:.2f} Pa")

st.divider()
st.caption(
    "Công thức: Darcy-Weisbach (ΔP = f·L/D·ρv²/2) | "
    "Hệ số f: Colebrook-White (lặp) | "
    "Chuyển tiếp Re 2300–4000: nội suy tuyến tính | "
    "Cao độ: ΔP_z = ρ·g·Δz (chỉ áp dụng chất lỏng) | "
    "Khí: quy đổi từ Nm³/h theo T & P thực tế (khí lý tưởng)"
)
