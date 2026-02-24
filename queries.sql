-- Join Students and grades
with pl as (
SELECT student_id, sum(duration_seconds), count(1)
FROM portal_logins u
group by student_id )
select * 
from pl
join test_grades as tg
on pl.student_id = tg.student_id

-- rank by grade 
select 
 rank() over(partition by subject order by grade desc) as rank_by_grade,
 student_id,
 subject,
 grade
from test_grades
order by subject , rank_by_grade asc;

-- Avg for more than 10 hours -- please note that in query i made it 4 hours so i be able to see results
with pl as (
SELECT student_id, sum(duration_seconds), count(1)
FROM portal_logins u
group by student_id 
having sum(duration_seconds) >= 4*60*60)
select tg.student_id, tg.subject, avg(grade) avg_grade, count(1) cn
  from pl
join test_grades tg on pl.student_id = tg.student_id
group by tg.student_id, tg.subject
order by student_id

