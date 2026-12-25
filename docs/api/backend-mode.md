# Backend Mode

## Endpoint

GET `/api/v1/backend-mode/`

## Description

Gives the current backend mode and whether delete logs is enabled or not.

## Response

(Collector Mode on and Delete Logs then off
Status: 200 OK

```json
{
  "collector_mode": true,
  "delete_logs": false
}
```

Collector Mode off and Delete Logs on
Status: 200 OK

```` json
{
  "collector_mode": false,
  "delete_logs": true
}
````


Collector Mode off and Delete Logs off
Status: 200 OK

```` json
{
  "collector_mode": false,
  "delete_logs": false
}
````