import streamlit as st
import pandas as pd
import random
import calendar
from datetime import datetime, time, timedelta

# --- 1. ตั้งค่ากะทำงาน (Config) ---
SHIFTS_CONFIG = {
    6:  {"code": "A", "start": time(6, 0),  "break_start": time(10, 0), "break_end": time(11, 0), "end": time(15, 0)},
    7:  {"code": "B", "start": time(7, 0),  "break_start": time(11, 0), "break_end": time(12, 0), "end": time(16, 0)},
    8:  {"code": "C", "start": time(8, 0),  "break_start": time(12, 0), "break_end": time(13, 0), "end": time(17, 0)},
    9:  {"code": "D", "start": time(9, 0),  "break_start": time(12, 0), "break_end": time(13, 0), "end": time(18, 0)},
    12: {"code": "E", "start": time(12, 0), "break_start": time(16, 0), "break_end": time(17, 0), "end": time(21, 0)},
}

# --- 2. ฟังก์ชันช่วยงาน (Utility) ---
def parse_schedule_value(val):
    """แปลงค่าจาก Excel เป็นข้อมูลกะ"""
    str_val = str(val).strip().upper()
    if str_val in ['OFF', 'PH', 'AL', 'SL', 'HOLIDAY', 'LEAVE', 'VACATION']:
        return None, "หยุด/ลา"
    if str_val in ['ZOOM', 'TRAIN']:
        return None, "Zoom"
    if str_val in ['ONSITE', 'OUT']:
        return None, "Onsite"
    
    try:
        import re
        match = re.search(r'(\d+)', str_val.split(':')[0]) 
        if match:
            num_val = int(match.group(1))
            if num_val in SHIFTS_CONFIG:
                return SHIFTS_CONFIG[num_val], "Normal"
    except:
        pass
    return None, "ไม่ระบุ/อื่นๆ"

def calculate_status(shift_info, status_type, current_time):
    if status_type == "หยุด/ลา": return "ลา/หยุด"
    elif status_type == "Zoom": return "อบรม (Zoom)"
    elif status_type == "Onsite": return "ออกนอกสถานที่ (Onsite)"
    
    if shift_info:
        s = shift_info
        if s["start"] <= current_time < s["end"]:
            if s["break_start"] <= current_time < s["break_end"]:
                return "พัก"
            else:
                return "ทำงานอยู่"
        else:
            return "เลิกงาน/ยังไม่เข้า"
    return "ไม่ระบุ"

# --- 3. ฟังก์ชันจัดตารางอัตโนมัติ (Auto-Scheduler) ---
def generate_schedule(employee_list, year, month):
    """
    employee_list: list of dict {'Name': '...', 'Location': '...'}
    Conditions:
    1. Mon-Fri: Each location must have at least one person at 08:00
    2. Weekend workers must have 1 weekday OFF
    """
    
    # 1. สร้างโครงสร้างวันที่
    num_days = calendar.monthrange(year, month)[1]
    dates = [datetime(year, month, day).date() for day in range(1, num_days + 1)]
    
    # สร้าง DataFrame เปล่า
    schedule_data = {d.strftime('%Y-%m-%d'): [] for d in dates}
    schedule_data['Name'] = [e['Name'] for e in employee_list]
    schedule_data['Location'] = [e['Location'] for e in employee_list]
    df_gen = pd.DataFrame(schedule_data)
    df_gen.set_index('Name', inplace=True)

    # แบ่งกลุ่มพนักงานตาม Location
    loc_groups = {}
    for e in employee_list:
        loc = e['Location']
        if loc not in loc_groups: loc_groups[loc] = []
        loc_groups[loc].append(e['Name'])

    # เริ่มจัดตาราง
    for d in dates:
        day_str = d.strftime('%Y-%m-%d')
        is_weekend = d.weekday() >= 5 # 5=Sat, 6=Sun
        
        if is_weekend:
            # --- เสาร์-อาทิตย์ ---
            # ตั้งค่า Default เป็น OFF ทุกคนก่อน
            df_gen[day_str] = "OFF"
            
            # สุ่มคนมาทำวันหยุด (สมมติภาคละ 1 คน)
            for loc, names in loc_groups.items():
                if not names: continue
                # สุ่มคนมาทำงาน (Rotation) - ในที่นี้สุ่ม 1 คนเพื่อให้เห็นภาพ
                worker = random.choice(names)
                df_gen.at[worker, day_str] = 8 # ให้เข้ากะ 8 โมง
                
                # *** กฎข้อ 2: ต้องหยุดวันธรรมดาชดเชย ***
                # หาวันในสัปดาห์นี้ (จันทร์-ศุกร์) ที่ยังว่างอยู่
                # (Logic แบบง่าย: สุ่มหยุด จันทร์ หรือ ศุกร์)
                week_start = d - timedelta(days=d.weekday()) # วันจันทร์ของวีคนั้น
                comp_off_candidates = []
                for i in range(5): # 0-4 (Mon-Fri)
                    comp_date = week_start + timedelta(days=i)
                    if comp_date.month == month: # ต้องอยู่ในเดือนเดียวกัน
                        comp_off_candidates.append(comp_date.strftime('%Y-%m-%d'))
                
                if comp_off_candidates:
                    off_day = random.choice(comp_off_candidates)
                    # Mark ว่าคนนี้ต้องหยุดวันนี้ (ใช้สัญลักษณ์พิเศษชั่วคราว หรือจำไว้)
                    # แต่เพื่อให้ง่าย เราจะเขียนทับในรอบ Weekday เลย
                    # ดังนั้นเราต้องทำ Loop Weekday ให้ฉลาดกว่านี้
                    pass 
                    # หมายเหตุ: เพื่อความง่ายของ Code ชุดนี้ ผมจะใช้วิธี Assign Weekday ก่อน แล้วค่อยมาแก้ OFF ทีหลัง
        else:
            # --- จันทร์-ศุกร์ ---
            # Default ทุกคนเข้า 09:00
            df_gen[day_str] = 9

    # --- Pass 2: แก้ไขกฎและ Comp Off ---
    # วนลูปรายสัปดาห์เพื่อจัดการวันหยุด
    cal = calendar.monthcalendar(year, month)
    for week in cal:
        # หาพนักงานที่จะทำงานเสาร์-อาทิตย์ในวีคนั้น
        sat_date = week[5]
        sun_date = week[6]
        
        workers_weekend = set()
        
        # จัดคนทำวันเสาร์ (ภาคละ 1 คน)
        if sat_date != 0:
            d_str = datetime(year, month, sat_date).strftime('%Y-%m-%d')
            for loc, names in loc_groups.items():
                if names:
                    w = random.choice(names)
                    df_gen.at[w, d_str] = 8
                    workers_weekend.add(w)
        
        # จัดคนทำวันอาทิตย์ (ภาคละ 1 คน - พยายามไม่ให้ซ้ำกับวันเสาร์ถ้าคนพอ)
        if sun_date != 0:
            d_str = datetime(year, month, sun_date).strftime('%Y-%m-%d')
            for loc, names in loc_groups.items():
                if names:
                    available = [n for n in names if n not in workers_weekend]
                    if not available: available = names # ถ้าคนน้อย ก็ทำซ้ำ
                    w = random.choice(available)
                    df_gen.at[w, d_str] = 8
                    workers_weekend.add(w)
        
        # ให้วันหยุดชดเชย (Comp Off) สำหรับคนที่ทำเสาร์/อาทิตย์
        weekdays = [day for day in week[:5] if day != 0]
        for w in workers_weekend:
            if weekdays:
                off_day = random.choice(weekdays)
                d_off_str = datetime(year, month, off_day).strftime('%Y-%m-%d')
                df_gen.at[w, d_off_str] = "OFF"

    # --- Pass 3: ตรวจสอบกฎข้อ 1 (จ-ศ ต้องมีคนเข้า 8 โมง) ---
    for d in dates:
        if d.weekday() >= 5: continue # ข้ามเสาร์อาทิตย์
        
        d_str = d.strftime('%Y-%m-%d')
        
        for loc, names in loc_groups.items():
            # เช็คว่าภาคนี้ ในวันนี้ มีใครเข้า 8 หรือยัง?
            current_shifts = df_gen.loc[names, d_str]
            has_8 = (current_shifts == 8).any()
            
            if not has_8:
                # ถ้าไม่มี ให้หาคนมาเข้า 8 (เลือกคนที่ไม่ใช่ OFF)
                candidates = [n for n in names if df_gen.at[n, d_str] != "OFF"]
                if candidates:
                    chosen = random.choice(candidates)
                    df_gen.at[chosen, d_str] = 8
                else:
                    # กรณีทุกคน OFF หมด (หายากแต่เป็นไปได้) -> ต้องบังคับ 1 คนมาทำ
                    if names:
                        forced = names[0]
                        df_gen.at[forced, d_str] = 8

    return df_gen

# --- 4. UI Main App ---
st.set_page_config(page_title="Team Scheduler & Dashboard", layout="wide")
st.title("📅 ระบบจัดการตารางงานทีม")

# สร้าง Tab แยกหน้าจอ
tab1, tab2 = st.tabs(["📊 ดูสถานะปัจจุบัน", "🤖 สร้างตารางงานอัตโนมัติ"])

# ================= TAB 1: DASHBOARD (โค้ดเดิม) =================
with tab1:
    st.header("เช็คสถานะพนักงาน")
    
    # Sidebar สำหรับ Tab 1
    with st.expander("ตั้งค่าการแสดงผล", expanded=True):
        use_real_time = st.checkbox("ใช้เวลาจริง", value=True)
        uploaded_file = st.file_uploader("อัปโหลดตารางงานปัจจุบัน (Excel/CSV)", type=["csv", "xlsx"])

    now = datetime.now()
    if use_real_time:
        current_time = now.time()
        selected_date = now.date()
        st.info(f"📅 วันที่: {selected_date} | ⏰ เวลา: {current_time.strftime('%H:%M:%S')}")
    else:
        selected_date = st.date_input("เลือกวันที่", now.date())
        sim_t = st.time_input("เลือกเวลา", now.time())
        current_time = sim_t
        st.warning(f"โหมดจำลอง: {selected_date} {current_time}")

    # Logic การอ่านไฟล์ (เหมือนเดิม)
    if uploaded_file:
        try:
            if uploaded_file.name.endswith('.csv'):
                df_raw = pd.read_csv(uploaded_file, header=None)
            else:
                df_raw = pd.read_excel(uploaded_file, header=None)

            # หา Header และประมวลผล (ตามโค้ดเดิม)
            header_row_idx = None
            for i, row in df_raw.iterrows():
                row_str = row.astype(str).str.upper().tolist()
                if any(x in str(row_str) for x in ["NICK NAME", "FULL NAME"]):
                    header_row_idx = i
                    break
            
            if header_row_idx is not None:
                df_raw.columns = df_raw.iloc[header_row_idx]
                df = df_raw[header_row_idx + 1:].reset_index(drop=True)
                
                # Logic หาวันที่ (ย่อ) ...
                target_day = str(selected_date.day)
                found_col = None
                for col in df.columns:
                    if str(col).strip() == target_day or str(col).strip() == selected_date.strftime("%Y-%m-%d"):
                        found_col = col
                        break
                
                # Logic แสดงผล ...
                if found_col:
                    name_col = next((c for c in df.columns if "NICK" in str(c).upper() or "NAME" in str(c).upper()), df.columns[2])
                    
                    results = []
                    for idx, row in df.iterrows():
                        name = row[name_col]
                        val = row[found_col]
                        if pd.isna(name): continue
                        shift_info, status_type = parse_schedule_value(val)
                        current_status = calculate_status(shift_info, status_type, current_time)
                        results.append({"ชื่อ": name, "กะ": val, "สถานะ": current_status})
                    
                    df_res = pd.DataFrame(results)
                    st.dataframe(df_res, use_container_width=True)
                else:
                    st.warning("ไม่พบวันที่ในไฟล์")
            else:
                st.error("ไม่พบหัวตาราง")
        except Exception as e:
            st.error(f"Error: {e}")

# ================= TAB 2: AUTO SCHEDULER (เพิ่มใหม่) =================
with tab2:
    st.header("🤖 สร้างตารางงานอัตโนมัติ")
    st.write("ระบบจะสร้างตารางใหม่ โดยยึดกฎ: 1. จ-ศ ทุกภาคต้องมีคนเข้า 8 โมง / 2. ทำงานเสาร์อาทิตย์ได้หยุดชดเชย")
    
    col_a, col_b = st.columns(2)
    with col_a:
        gen_month = st.selectbox("เลือกเดือน", range(1, 13), index=now.month % 12)
    with col_b:
        gen_year = st.number_input("เลือกปี (C.E.)", value=now.year)
        
    st.info("💡 ระบบจะดึงรายชื่อและภาค (Location) จากไฟล์ที่คุณอัปโหลดใน Tab แรก")
    
    if st.button("🚀 สร้างตารางงาน (Generate)"):
        if uploaded_file is None:
            st.error("กรุณาอัปโหลดไฟล์ที่มีรายชื่อพนักงานใน Tab แรกก่อนครับ")
        else:
            try:
                # ดึงรายชื่อจากไฟล์ที่อัปโหลด
                # (ใช้ Logic เดียวกับ Tab 1 เพื่อดึง Location และ Name)
                # ... [Code ดึงรายชื่อซ้ำจากข้างบนเพื่อให้ชัวร์] ...
                header_row_idx = None
                for i, row in df_raw.iterrows():
                    row_str = row.astype(str).str.upper().tolist()
                    if "NICK NAME" in str(row_str) or "FULL NAME" in str(row_str):
                        header_row_idx = i
                        break
                
                df_raw.columns = df_raw.iloc[header_row_idx]
                df_roster = df_raw[header_row_idx + 1:].reset_index(drop=True)
                
                # หาคอลัมน์ชื่อและ Location
                name_col = next((c for c in df_roster.columns if "NICK" in str(c).upper() or "NAME" in str(c).upper()), None)
                loc_col = next((c for c in df_roster.columns if "LOCATION" in str(c).upper() or "TEAM" in str(c).upper()), None)
                
                if name_col and loc_col:
                    employees = []
                    for _, row in df_roster.iterrows():
                        if pd.notna(row[name_col]):
                            # Clean Location (เช่น 'WFH / Leader' -> 'WFH')
                            raw_loc = str(row[loc_col])
                            clean_loc = raw_loc.split('/')[0].strip() if '/' in raw_loc else raw_loc
                            employees.append({'Name': row[name_col], 'Location': clean_loc})
                    
                    # เริ่มสร้างตาราง
                    df_new_schedule = generate_schedule(employees, gen_year, gen_month)
                    
                    st.success(f"✅ สร้างตารางสำเร็จ! ({len(employees)} คน)")
                    st.dataframe(df_new_schedule)
                    
                    # ปุ่มดาวน์โหลด
                    csv = df_new_schedule.to_csv().encode('utf-8-sig') # ใช้ utf-8-sig ให้อ่านไทยใน Excel ได้
                    st.download_button(
                        label="📥 ดาวน์โหลดไฟล์ CSV",
                        data=csv,
                        file_name=f"schedule_{gen_year}_{gen_month}.csv",
                        mime='text/csv',
                    )
                else:
                    st.error("ไม่พบคอลัมน์ Name หรือ Location ในไฟล์ต้นฉบับ")
                    
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาด: {e}")