create table if not exists outcome (
  uid text primary key, ts timestamptz default now(), tool text, kind text,
  tech text, bucket text, exit int, yield int, target text, ctx jsonb,
  win int, reward real, verified bool, duplicate bool, host text, run_id text);
create table if not exists arm (
  tool text, bucket text, a real, b real, n int, updated_at timestamptz,
  primary key (tool, bucket));
create table if not exists finding (
  uid text primary key, ts timestamptz default now(), target text, title text,
  severity text, evidence text, verified bool, report text);
alter table outcome enable row level security;
alter table arm enable row level security;
alter table finding enable row level security;
grant all on outcome, arm, finding to anon, authenticated;
do $$ begin
  create policy anon_all on outcome for all to anon using (true) with check (true);
  create policy anon_all on arm for all to anon using (true) with check (true);
  create policy anon_all on finding for all to anon using (true) with check (true);
exception when duplicate_object then null; end $$;
