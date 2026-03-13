import datetime
import calendar

def get_third_wednesday(year, month):
    c = calendar.Calendar(firstweekday=calendar.SUNDAY)
    monthcal = c.monthdatescalendar(year, month)
    wednesdays = [day for week in monthcal for day in week if day.weekday() == calendar.WEDNESDAY and day.month == month]
    return wednesdays[2]

def generate_active_contracts(start_date=None, num_contracts=18):
    if start_date is None:
        start_date = datetime.date.today()
        
    quarter_months = [3, 6, 9, 12]
    contract_codes = {3: 'H', 6: 'M', 9: 'U', 12: 'Z'}
    
    # We want to find the MOST RECENT roll date that is < start_date
    # Or actually, the user said "before 19th Mar", meaning on the 18th (3rd wed) the front is STILL Z25.
    # It rolls ON the 19th. So if start_date <= roll_date, we haven't rolled yet.
    
    # Let's assess the 4 quarters of the current year, plus December of prev year
    test_dates = [
        (start_date.year - 1, 12),
        (start_date.year, 3),
        (start_date.year, 6),
        (start_date.year, 9),
        (start_date.year, 12)
    ]
    
    front_year = None
    front_month = None
    
    for i in range(len(test_dates) - 1):
        prev_y, prev_m = test_dates[i]
        next_y, next_m = test_dates[i+1]
        
        roll_date = get_third_wednesday(next_y, next_m)
        
        if start_date <= roll_date:
            front_year = prev_y
            front_month = prev_m
            break
            
    if front_year is None:
        # It's after the December roll date, so the front is December of start_date.year
        front_year = start_date.year
        front_month = 12
        
    contracts = []
    curr_month = front_month
    curr_year = front_year
    
    for _ in range(num_contracts):
        code = contract_codes[curr_month]
        yr_str = str(curr_year)[-2:]
        contracts.append(f"SRA{code}{yr_str}")
        
        curr_month += 3
        if curr_month > 12:
            curr_month = 3
            curr_year += 1
            
    return contracts

def test():
    tests = [
        datetime.date(2026, 3, 11),  # Before Mar roll -> Z25
        datetime.date(2026, 3, 18),  # On Mar roll -> Z25
        datetime.date(2026, 3, 19),  # After Mar roll -> H26
        datetime.date(2026, 6, 17),  # On Jun roll -> H26
        datetime.date(2026, 6, 18),  # After Jun roll -> M26
    ]
    
    for d in tests:
        contracts = generate_active_contracts(d, num_contracts=4)
        print(f"Date: {d} | Active Contracts: {contracts}")

if __name__ == "__main__":
    test()
