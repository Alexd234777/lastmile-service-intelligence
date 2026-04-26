# Data Dictionary

## support_tickets

| Field | Type | Description |
| --- | --- | --- |
| ticket_id | text | Unique support ticket identifier. |
| created_at | datetime | Ticket creation timestamp. |
| resolved_at | datetime | Resolution timestamp for closed work. |
| channel | text | Customer contact channel such as Phone, Chat, Email, Mobile App, or Store Escalation. |
| category | text | Business reason for the case. |
| severity | text | Operational priority: P1, P2, P3, or P4. |
| status | text | Resolved, Closed, Open, or Escalated. |
| assigned_team | text | Team responsible for resolution. |
| reopen_count | integer | Number of times the case reopened after initial work. |
| first_contact_resolved | integer | 1 when resolved during the first interaction, else 0. |
| customer_region | text | Customer region. |
| satisfaction_score | real | Customer satisfaction score from 1.0 to 5.0. |
| queue_wait_seconds | integer | Contact center wait-time proxy. |

## deliveries

| Field | Type | Description |
| --- | --- | --- |
| delivery_id | text | Unique appliance delivery identifier. |
| scheduled_date | date | Planned delivery date. |
| promised_window_start | datetime | Start of customer delivery window. |
| promised_window_end | datetime | End of customer delivery window. |
| completed_at | datetime | Completion timestamp for delivered orders. |
| region | text | Delivery region. |
| service_type | text | Delivery Only, Delivery and Install, or Install Follow-up. |
| status | text | Delivered, Rescheduled, Failed, or Cancelled. |
| appliance_category | text | Appliance type. |
| technician_id | text | Field technician identifier. |
| ticket_id | text | Optional linked support ticket. |
| delay_reason | text | Reason for exception when status is not delivered. |

## Metric Definitions

| Metric | Definition |
| --- | --- |
| SLA Met % | Resolved tickets completed inside the severity-based SLA target. |
| First Contact Resolution % | Average of tickets flagged as resolved during the first customer interaction. |
| Avg Queue Wait Minutes | Average queue wait seconds divided by 60. |
| Avg CSAT | Average satisfaction score on resolved or closed tickets. |
| Delivery Exceptions | Deliveries with Failed, Rescheduled, or Cancelled status. |
| Open Backlog | Tickets still Open or Escalated. |

