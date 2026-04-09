import os
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

# Mock Market Data
ASSETS = {
    "Stocks": [
        {"name": "Apple (AAPL)", "return": 0.12, "risk": 0.20, "pe": 28, "revenue": "380B", "type": "Stocks"},
        {"name": "Microsoft (MSFT)", "return": 0.10, "risk": 0.18, "pe": 35, "revenue": "211B", "type": "Stocks"},
        {"name": "Alphabet (GOOGL)", "return": 0.15, "risk": 0.22, "pe": 25, "revenue": "282B", "type": "Stocks"},
    ],
    "Mutual Funds": [
        {"name": "Vanguard Total Stock (VTI)", "return": 0.08, "risk": 0.15, "pe": "N/A", "revenue": "N/A", "type": "Mutual Funds"},
        {"name": "Fidelity 500 (FXAIX)", "return": 0.09, "risk": 0.14, "pe": "N/A", "revenue": "N/A", "type": "Mutual Funds"},
        {"name": "T. Rowe Price Growth (PRGFX)", "return": 0.10, "risk": 0.16, "pe": "N/A", "revenue": "N/A", "type": "Mutual Funds"},
    ],
    "Bonds": [
        {"name": "Vanguard Total Bond (BND)", "return": 0.03, "risk": 0.05, "pe": "N/A", "revenue": "N/A", "type": "Bonds"},
        {"name": "iShares Core US Aggregate (AGG)", "return": 0.035, "risk": 0.06, "pe": "N/A", "revenue": "N/A", "type": "Bonds"},
        {"name": "iShares 20+ Year Treasury (TLT)", "return": 0.04, "risk": 0.10, "pe": "N/A", "revenue": "N/A", "type": "Bonds"},
    ]
}

def calculate_monthly_investment(target, expected_return, years):
    if target <= 0 or years <= 0:
        return 0
    monthly_rate = expected_return / 12
    months = years * 12
    if monthly_rate == 0:
        return target / months
    pmt = (target * monthly_rate) / (((1 + monthly_rate) ** months) - 1)
    return round(pmt, 2)

class AdvisorAPIHandler(SimpleHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200, "ok")
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header("Access-Control-Allow-Headers", "X-Requested-With, Content-type")
        self.end_headers()

    def do_POST(self):
        parsed_path = urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        if parsed_path.path == '/api/analyze':
            try:
                user_input = json.loads(post_data.decode('utf-8'))
                age = int(user_input.get('age', 30))
                duration = int(user_input.get('duration', 10))
                risk_tolerance = str(user_input.get('risk_tolerance', 'medium')).lower()
                amount = float(user_input.get('amount', 0))
                target_amount = float(user_input.get('target_amount', 0))
                goal = str(user_input.get('goal', ''))

                # Risk Assessment Engine
                age_score = max(0, 100 - age)
                duration_score = min(duration * 5, 50)
                risk_mapping = {"low": 10, "medium": 30, "high": 50}
                tolerance_score = risk_mapping.get(risk_tolerance, 30)
                total_score = age_score + duration_score + tolerance_score
                
                if total_score < 100:
                    risk_level = "Low"
                    alloc_percentages = {"Stocks": 20, "Mutual Funds": 40, "Bonds": 40}
                elif total_score < 140:
                    risk_level = "Medium"
                    alloc_percentages = {"Stocks": 50, "Mutual Funds": 30, "Bonds": 20}
                else:
                    risk_level = "High"
                    alloc_percentages = {"Stocks": 80, "Mutual Funds": 15, "Bonds": 5}

                portfolio_assets = {"Stocks": [], "Mutual Funds": [], "Bonds": []}
                overall_return = 0
                overall_risk = 0
                
                for category in alloc_percentages.keys():
                    weight = alloc_percentages[category] / 100.0
                    category_assets = ASSETS[category]
                    asset_weight = weight / len(category_assets)
                    for asset in category_assets:
                        reason = f"Allocated due to {risk_level.lower()} risk profile."
                        if category == "Stocks":
                            reason += f" Strong financials with PE of {asset['pe']} and {asset['revenue']} revenue. Offers high growth potential."
                        elif category == "Bonds":
                            reason += " Provides stability and fixed income to offset portfolio volatility."
                        else:
                            reason += " Broad market exposure for diversification and balanced growth."
                            
                        portfolio_assets[category].append({
                            "name": asset["name"],
                            "percentage": round(asset_weight * 100, 2),
                            "expected_return": asset["return"] * 100,
                            "reason": reason
                        })
                        overall_return += asset_weight * asset["return"]
                        overall_risk += asset_weight * asset["risk"]

                overall_return = round(overall_return, 4)
                overall_risk = round(overall_risk, 4)
                
                return_1y = amount * (1 + overall_return) ** 1
                return_5y = amount * (1 + overall_return) ** 5
                
                chart_years = [0, 1, 2, 3, 4, 5]
                chart_data = [round(amount * (1 + overall_return) ** y, 2) for y in chart_years]
                
                goal_monthly = 0
                goal_suggestion = ""
                if target_amount > 0 and duration > 0:
                    goal_monthly = calculate_monthly_investment(target_amount, overall_return, duration)
                    goal_suggestion = f"To hit your goal of ${target_amount:,.2f} for '{goal}' in {duration} years, we estimate you need to invest ${goal_monthly:,.2f} monthly, factoring in an expected {overall_return*100:.2f}% annual return."
                else:
                    goal_suggestion = "No explicit future target amount set. Focus on consistent contributions and long-term compounding based on your recommended allocation."

                explanation = (
                    f"Based on your profile (Age: {age}, Duration: {duration} yrs, Tolerance: {risk_tolerance.capitalize()}), "
                    f"our AI engine categorizes you as a {risk_level} risk investor. "
                    f"We optimized your portfolio with {alloc_percentages['Stocks']}% in Stocks, "
                    f"{alloc_percentages['Mutual Funds']}% in Mutual Funds, and {alloc_percentages['Bonds']}% in Bonds. "
                    f"This balance aims for an expected return of {overall_return*100:.2f}% while minimizing risk (Volatility: {overall_risk*100:.2f}%)."
                )

                response = {
                    "risk_level": risk_level,
                    "allocation": alloc_percentages,
                    "assets": portfolio_assets,
                    "metrics": {
                        "expected_return": round(overall_return * 100, 2),
                        "volatility": round(overall_risk * 100, 2)
                    },
                    "projections": {
                        "year_1": round(return_1y, 2),
                        "year_5": round(return_5y, 2),
                        "chart_years": chart_years,
                        "chart_data": chart_data
                    },
                    "goal_plan": {
                        "monthly_investment": goal_monthly,
                        "suggestion": goal_suggestion
                    },
                    "explanation": explanation
                }
                self.wfile.write(json.dumps(response).encode('utf-8'))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
                
        elif parsed_path.path == '/api/chat':
            try:
                user_msg = json.loads(post_data.decode('utf-8'))
                text = user_msg.get('message', '').lower()
                reply = "I'm your intelligent advisory assistant. I'm here to help you understand your portfolio, stocks, mutual funds, and risk! Please ask me a question."
                if "stock" in text:
                    reply = "Stocks represent ownership in a corporation. They generally offer the highest potential returns but come with higher short-term price volatility."
                elif "bond" in text:
                    reply = "When you buy a bond, you're lending money to an entity (like a government or corporation). They are typically lower risk and provide steady interest income."
                elif "mutual fund" in text:
                    reply = "A mutual fund pools money from many investors to buy a diversified set of securities. It's a great way to instantly diversify your portfolio!"
                elif "risk" in text:
                    reply = "Risk is the chance your investments might lose value. We assess your risk tolerance to build a portfolio that lets you sleep well at night while still growing your wealth."
                elif "return" in text:
                    reply = "Expected return is our best estimate of how much your money will grow annually, based on historical market data and Modern Portfolio Theory."
                elif "hi" in text or "hello" in text:
                    reply = "Hello there! I am your AI financial advisor assistant. How can I help you today?"
                self.wfile.write(json.dumps({"reply": reply}).encode('utf-8'))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
        else:
            self.wfile.write(json.dumps({"error": "Path not found"}).encode('utf-8'))

def run(server_class=HTTPServer, handler_class=AdvisorAPIHandler, port=8000):
    frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
    os.chdir(frontend_path) # Serve frontend files by default
    server_address = ('127.0.0.1', port)
    httpd = server_class(server_address, handler_class)
    print(f'Starting native zero-dependency server on port {port}...')
    print(f'Open http://127.0.0.1:{port} in your browser.')
    httpd.serve_forever()

if __name__ == '__main__':
    run()
