drop table if exists raw_transactions, raw_accounts;



create table if not exists raw_transactions (
    tx_id              bigint generated always as identity primary key,
    ts                 timestamp not null,
    from_bank          text not null,
    from_account       text not null,
    to_bank            text not null,
    to_account         text not null,
    amount_received    numeric not null,
    receiving_currency text not null,
    amount_paid        numeric not null,
    payment_currency   text not null,
    payment_format     text not null,
    is_laundering      smallint not null
);

copy raw_transactions(ts, from_bank, from_account, to_bank, to_account,
                       amount_received, receiving_currency, amount_paid,
                       payment_currency, payment_format, is_laundering)

from '/data/raw/HI-Small_Trans.csv'
with (format csv, header True);

create index if not exists idx_tx_from on raw_transactions (from_account);
create index if not exists idx_tx_to   on raw_transactions (to_account);
create index if not exists idx_tx_ts   on raw_transactions (ts);



create table if not exists raw_accounts (
    row_id         bigint generated always as identity primary key,
    bank_name      text,
    bank_id        text,
    account_number text,
    entity_id      text,
    entity_name    text
);

copy raw_accounts (bank_name, bank_id, account_number, entity_id, entity_name)
from '/data/raw/HI-Small_accounts.csv'
with (format csv, header true);

create index if not exists idx_acc_entity on raw_accounts (entity_id);
create index if not exists idx_acc_number on raw_accounts (account_number);
