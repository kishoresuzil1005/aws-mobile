from datetime import datetime, timedelta
from app.services.aws.client import get_boto3_client

def get_daily_costs(region: str = None, days: int = 30):
    """
    Fetches daily amortized costs from AWS Cost Explorer for the last X days.
    """
    client = get_boto3_client('ce', region)
    
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    
    try:
        response = client.get_cost_and_usage(
            TimePeriod={
                'Start': start_date.strftime('%Y-%m-%d'),
                'End': end_date.strftime('%Y-%m-%d')
            },
            Granularity='DAILY',
            Metrics=['AmortizedCost'],
            GroupBy=[
                {'Type': 'DIMENSION', 'Key': 'SERVICE'}
            ]
        )
        
        results = response.get('ResultsByTime', [])
        formatted_results = []
        
        for result in results:
            daily_total = 0.0
            breakdown = {}
            for group in result.get('Groups', []):
                service_name = group['Keys'][0]
                amount = float(group['Metrics']['AmortizedCost']['Amount'])
                breakdown[service_name] = amount
                daily_total += amount
                
            formatted_results.append({
                "date": result['TimePeriod']['Start'],
                "total_cost": daily_total,
                "currency": "USD",
                "breakdown": breakdown
            })
            
        return formatted_results
    except Exception as e:
        print(f"Error fetching Cost Explorer data: {e}")
        return []
