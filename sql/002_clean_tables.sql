
drop table if exists transactions, accounts;

create table accounts as
select ltrim(bank_id, '0') || ':' || account_number as acct_key,
       ltrim(bank_id, '0') as bank,
       account_number, bank_name, entity_id, entity_name
from raw_accounts;

alter table accounts add primary key (acct_key);

create table transactions as
select tx_id, ts,
       ltrim(from_bank, '0') || ':' || from_account as src,
       ltrim(to_bank, '0') || ':' || to_account as dst,
       amount_paid, payment_currency,
       amount_received, receiving_currency,
       payment_format,
       (ltrim(from_bank, '0') = ltrim(to_bank, '0') and from_account = to_account) as is_self,
       (ts >= '2022-09-11') as in_tail,
       is_laundering
from raw_transactions;

alter table transactions add primary key (tx_id);
create index on transactions (src);
create index on transactions (dst);
create index on transactions (ts);
