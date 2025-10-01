classDiagram
direction BT
class accounts {
   integer client_id
   numeric(12,2) balance
   timestamp open_date
   integer id
}
class chat_history {
   varchar(100) session_id
   jsonb history
   timestamp updated_at
   integer id
}
class clients {
   varchar(100) name
   date birth_date
   varchar(100) region
   integer id
}
class transactions {
   integer account_id
   numeric(12,2) amount
   timestamp date
   varchar(50) type
   integer id
}

accounts  -->  clients : client_id:id
transactions  -->  accounts : account_id:id
