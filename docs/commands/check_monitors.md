# Check Monitors

This command checks the status of all registered monitors.

## Command

```bash
python manage.py check_monitors
```

## Description

This command iterates through all enabled monitors in the system and checks their current status.  
For each monitor, it records the result in a new `MonitorCheck` model instance. The result includes the monitor's status, response time, and HTTP status code where applicable.  
The recorded checks can be viewed in the admin panel or queried through the database. They will later be used by the Uptime page.

## Usage

This command should be run by a cron job or a scheduled task to ensure that the status of monitors is checked regularly.
Here is an example for a cron job that runs the command every 5 minutes:

```shell
# NDM uptime checks – enable when the monitoring image is deployed
*/5 * * * * docker exec ndm-backend python manage.py check_monitors
```