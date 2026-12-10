-- Run once in Supabase: SQL Editor -> New query -> paste -> Run

-- One row per (source, city, state). Never one big file.
create table if not exists city_cache (
  cache_key  text primary key,
  source     text   not null,
  city       text   not null,
  state      text   not null,
  payload    jsonb  not null,
  fetched_at bigint not null
);

-- One row per real API call, so the monthly quota survives app sleeps.
create table if not exists api_call_log (
  id        bigint generated always as identity primary key,
  cache_key text   not null,
  called_at bigint not null
);
create index if not exists idx_api_call_log_called_at on api_call_log (called_at);

-- Lock the tables: only your secret server key can read or write them.
alter table city_cache   enable row level security;
alter table api_call_log enable row level security;
