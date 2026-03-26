POLICY_TEXT = """
Employee Attendance &amp; Payroll Rules
This report explains how your daily logs are processed and how they affect your monthly salary.
1. Daily Working Hours
 Shift Timings : 8:55 AM — 5:30 PM
 Total Office Time: 515 Minutes
 Lunch Break: 30 Minutes
 Target Working Time: 485 Minutes per day

2. Attendance &amp; Late Policy
Your &quot;Late Status&quot; is tracked daily and color-coded on your report:
Status Rule Color Code
Ontime Arrival at or before 8:55 AM. Green
Waive off Arrival after 8:55 AM (Only for the first 3 instances per month). Yellow
Late Arrival after 8:55 AM (From the 4th instance onwards). Red

Late Penalty: Each &quot;Late&quot; status (Red) after the first 3 waived instances will result in a
deduction of Rs. 50.

3. Punching &amp; Discipline (Punch Status)
To ensure accurate records, employees are required to punch 4 times daily (In, Lunch Out,
Lunch In, Out).
 Punch OK: All required punches recorded correctly. (Green)
 Punch Penalty: Missing punches while being present for the full shift. (Red)
o Only 2 punches: Rs. 100 deduction
o Only 3 punches: Rs. 50 deduction

4. Working Minutes Balance (Net Mins) &amp; Overtime Policy
To ensure fairness across the team, your total active working time is tracked daily. After
deducting the 30-minute lunch break, the target is 485 minutes per shift.
 Overtime (OT): Any minutes worked beyond 485 minutes. (Light Green)
o Capping Rule: To maintain work-life balance and operational standards, daily
OT is capped at 15 minutes per day for adjustment purposes.

 Shortfall (Less Hours): Any minutes short of the 485-minute requirement. (Light Red)
 Net Adjustments: At the end of the month, your total &quot;Less Hours&quot; are offset by your
&quot;Overtime&quot; (subject to the 15-min daily cap).
Calculation: {Net Deficit} = {Total Less Hours} - {Total Capped Overtime}
o Any remaining deficit is converted into &quot;Net Absents&quot; and deducted from the
monthly salary.

5. Absents &amp; Sundays
 Present: Regular working day. (Green)
 Absent: No logs found for a working day. (Red)
 Sunday / Holiday: Weekly offs or gazetted holidays. (Yellow)

6. Final Salary Calculation
Your net payable amount is calculated as follows:
$$\text{Net Salary} = (\text{Base Salary} + \text{Extra Work}) - (\text{Absent Deduction} +
\text{Late Penalties} + \text{Punch Penalties})$$
Note: &quot;Net Absents&quot; used for deduction is calculated by adjusting your &quot;Less Hours&quot; or &quot;OT&quot;
minutes against your total absent days.
6. Bonus, Incentives &amp; Career Growth
To reward excellence and consistent performance, the following policy applies:
 Performance Bonus (Rs 1,000): Employees who demonstrate exceptional discipline and
efficiency qualify for a monthly bonus of Rs 1,000. To qualify, you must meet both of
the following criteria:
o Rank: Achieve a position in the Top 3 (Rank 1, 2, or 3) for the month.
o Score: Maintain a Performance Score of 79% or higher.

 Annual Increments: Consistency is key. Employees who maintain a Top 3 rank for
consecutive months will be prioritized for annual salary increments and professional
promotions.
 Sales Incentive: In addition to the performance bonus, a variable Incentive may be
awarded. This is applicable only when the company’s targets for Sales Volume and Net
Profit Margins are successfully established for the period.

[You can hardcode or replace this text with your exact official policy right here in policy_content.py]
"""