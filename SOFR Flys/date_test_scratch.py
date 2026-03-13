import datetime
import calendar

def get_third_wednesday(year, month):
    """Returns a datetime.date object for the 3rd Wednesday of the given month/year."""
    c = calendar.Calendar(firstweekday=calendar.SUNDAY)
    # Filter for Wednesdays (calendar.WEDNESDAY is 2)
    monthcal = c.monthdatescalendar(year, month)
    
    wednesdays = [day for week in monthcal for day in week if day.weekday() == calendar.WEDNESDAY and day.month == month]
    
    return wednesdays[2]

def generate_active_contracts(start_date=None, num_contracts=6):
    """Generates the active SR3 contracts based on the given date."""
    if start_date is None:
        start_date = datetime.date.today()
        
    quarter_months = [3, 6, 9, 12]
    contract_codes = {3: 'H', 6: 'M', 9: 'U', 12: 'Z'}
    
    # Find the FRONT contract month
    front_year = start_date.year
    front_month = None
    
    for qm in quarter_months:
        roll_date = get_third_wednesday(front_year, qm)
        if start_date <= roll_date: # We are BEFORE or exactly ON the roll date
            front_month = qm
            break
            
    if front_month is None:
        # Rolled past December, front is March of Next Year
        front_month = 3
        front_year += 1
        
    # Generate the chain
    contracts = []
    curr_month = front_month
    curr_year = front_year
    
    for _ in range(num_contracts):
        code = contract_codes[curr_month]
        yr_str = str(curr_year)[-2:] # '24', '25', '26'
        contracts.append(f"SR{code}{yr_str}")
        
        # Advance to next quarter
        curr_month += 3
        if curr_month > 12:
            curr_month = 3
            curr_year += 1
            
    return contracts

def test():
    tests = [
        datetime.date(2026, 3, 11),  # Before Mar roll
        datetime.date(2026, 3, 18),  # On Mar roll
        datetime.date(2026, 3, 19),  # After Mar roll
        datetime.date(2026, 6, 15),  # Before Jun roll
        datetime.date(2026, 12, 18)  # After Dec roll
    ]
    
    for d in tests:
        contracts = generate_active_contracts(d, num_contracts=4)
        print(f"Date: {d} | Active Contracts: {contracts}")

if __name__ == "__main__":
    test()
