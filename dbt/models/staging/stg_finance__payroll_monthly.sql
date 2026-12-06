select
    employee_id,
    payroll_month,
    area,
    job_title,
    base_salary,
    commission,
    employer_charges
from {{ source('raw_finance', 'payroll_monthly') }}
