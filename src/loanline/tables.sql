-- One row per step, in the order they happened. An offer's first step carries its id as the event id.
create table steps as
select row_number() over () as nr, app, step, phase, moment, person,
       coalesce(offer, case when step = 'O_Create Offer' then event end) as offer, amount, terms, instalment
from raw_events;

create table apps as select * from raw_apps;

-- One row per application: when it started, how it ended, and the first time each milestone was reached.
create table journeys as
select app,
       min(moment) as started,
       min(moment) filter (step = 'A_Complete') as offered,
       min(moment) filter (step like 'O_Sent%') as sent,
       min(moment) filter (step = 'O_Returned') as returned,
       min(moment) filter (step = 'A_Validating') as checked,
       min(moment) filter (step in ('A_Pending', 'A_Denied', 'A_Cancelled')) as ended,
       case arg_min(step, moment) filter (step in ('A_Pending', 'A_Denied', 'A_Cancelled'))
            when 'A_Pending' then 'paid' when 'A_Denied' then 'denied' when 'A_Cancelled' then 'cancelled' else 'open' end as outcome,
       count(*) filter (step in ('A_Pending', 'A_Denied', 'A_Cancelled')) as endings,
       count(*) filter (step = 'A_Incomplete') as sent_back
from steps group by app;

-- One row per offer. maker is the person who made it.
create table offers as
select offer, any_value(app) as app, any_value(person) filter (step = 'O_Create Offer') as maker,
       max(amount) as amount, max(terms) as terms, max(instalment) as instalment,
       bool_or(step like 'O_Sent%') as sent, bool_or(step = 'O_Returned') as returned, bool_or(step = 'O_Accepted') as accepted,
       bool_or(step in ('O_Cancelled', 'O_Refused')) as closed
from steps where step like 'O!_%' escape '!' and offer is not null group by offer;

-- Who holds the application between two status changes, up to its ending.
create table legs as
with status as (
  select s.app, s.nr, s.step, s.moment,
         lead(s.moment) over (partition by s.app order by s.moment, s.nr) as next_at,
         lead(s.step) over (partition by s.app order by s.moment, s.nr) as next_step
  from steps s join journeys j using (app)
  where s.step like 'A!_%' escape '!' and (j.ended is null or s.moment <= j.ended)
)
select app, nr, moment, next_step,
       case when step = 'A_Complete' then 'waiting for customer'
            when step = 'A_Validating' then 'checking papers'
            when step = 'A_Incomplete' then 'papers missing'
            else 'application and offer' end as stage,
       epoch(next_at - moment) / 86400.0 as days
from status where next_at is not null;
