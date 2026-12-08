from ..ai import LEARNING, ROLES

ROLE_TOOLS = {
    "Excel": ("Microsoft Excel", "Clean a small sales sheet and build a PivotTable to compare totals."),
    "Statistics": ("Excel or a Python notebook", "Calculate summary statistics and explain what the sample can support."),
    "Linux": ("Linux terminal", "Inspect a service, read its logs and document a reproducible fix."),
    "CI/CD": ("GitHub Actions", "Create a pipeline that runs tests and saves a build artifact."),
    "Networking": ("DNS lookup and curl", "Trace a request from name resolution to an HTTP response."),
}

PROVIDERS = {
    "amazon": {
        "url": "https://aws.amazon.com/getting-started/",
        "application": ("AWS Lambda and Amazon CloudWatch", "Sketch how to deploy an endpoint and diagnose a failed request from logs."),
        "data": ("Amazon S3 and Amazon Athena", "Sketch how to store CSV files and query sales totals."),
        "platform": ("AWS IAM and Amazon ECS", "Sketch a least-privilege deployment and explain how you would roll back a container."),
    },
    "microsoft": {
        "url": "https://learn.microsoft.com/en-us/azure/",
        "application": ("Azure App Service and Application Insights", "Sketch an API deployment and explain how to trace a failed request."),
        "data": ("Power BI and Azure SQL", "Sketch a dashboard backed by a SQL query and explain how you would validate totals."),
        "platform": ("Azure Kubernetes Service and Azure Monitor", "Sketch a container deployment and explain how a readiness or CPU alert would be investigated."),
    },
    "google": {
        "url": "https://cloud.google.com/docs",
        "application": ("Cloud Run and Cloud Logging", "Sketch how a containerized API would be deployed and how you would inspect a failed request."),
        "data": ("BigQuery and Looker Studio", "Sketch a reporting query and explain how to validate aggregates before charting them."),
        "platform": ("Google Kubernetes Engine and Cloud Monitoring", "Sketch a workload deployment and explain how you would diagnose unhealthy pods."),
    },
}


def preparation_tools(role, company_id, gaps):
    tools = []
    for skill in ROLES[role]:
        name, exercise = ROLE_TOOLS.get(skill, (skill, None))
        learning, url = LEARNING.get(skill, (None, None))
        tools.append({"name": name, "practice": exercise or learning, "url": url,
                      "priority": "Practice next" if skill in gaps else "Review"})
    provider = PROVIDERS.get(company_id)
    if provider:
        track = {
            "Data Analyst": "data", "Cloud Engineer": "platform", "DevOps Engineer": "platform",
        }.get(role, "application")
        name, exercise = provider[track]
        tools.append({"name": name, "practice": exercise, "url": provider["url"],
                      "priority": "Company ecosystem"})
    return tools
