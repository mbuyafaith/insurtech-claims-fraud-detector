import pandas as pd

print("=" * 65)
print("INSURTECH CLAIMS FRAUD DETECTOR - Faith Mbuya")
print("=" * 65)
print("")

policies = pd.read_csv("policies.csv")
claims = pd.read_csv("claims.csv")

df = claims.merge(policies, on=["PolicyID","Customer"], how="left", suffixes=("_claim","_policy"))
df["ClaimDate"] = pd.to_datetime(df["ClaimDate"])
df["StartDate"] = pd.to_datetime(df["StartDate"])

print(f"Total Policies Sold: {len(policies)}")
print(f"Total Claims Made: {len(claims)}")
print(f"Total Premium Collected: KSh {policies['PremiumKES'].sum():,}")
print(f"Total Claims Paid / Requested: KSh {claims['ClaimAmountKES'].sum():,}")
print(f"Claim Rate: {len(claims)/len(policies)*100:.1f}% of policies claimed")
print("")

alerts = []

print("--- RULE 1: CLAIM TOO SOON < 14 DAYS - POSSIBLE FRAUD ---")
too_soon = df[df["DaysAfterPolicy"] <= 14]

if len(too_soon) == 0:
    print("No early claims. Good!")
else:
    for _, row in too_soon.iterrows():
        print(f"FLAG: {row['Customer']} claimed KSh {row['ClaimAmountKES']:,} only {row['DaysAfterPolicy']} days after buying {row['Product']} policy!")
        alerts.append({
            "Customer": row["Customer"],
            "PolicyID": row["PolicyID"],
            "ClaimID": row["ClaimID"],
            "Date": row["ClaimDate"].date(),
            "Reason": f"Claim Too Soon - {row['DaysAfterPolicy']} days after policy",
            "ClaimAmount": row["ClaimAmountKES"],
            "Risk": "HIGH"
        })
print("")

print("--- RULE 2: CLAIM > 5X PREMIUM - CHECK IF LEGIT ---")
df["Claim_vs_Premium"] = df["ClaimAmountKES"] / df["PremiumKES"]
big_claim = df[df["Claim_vs_Premium"] > 5]

for _, row in big_claim.iterrows():
    print(f"FLAG: {row['Customer']} - Premium KSh {row['PremiumKES']:,} but Claimed KSh {row['ClaimAmountKES']:,} = {row['Claim_vs_Premium']:.1f}X premium! Product: {row['Product']}")
    alerts.append({
        "Customer": row["Customer"],
        "PolicyID": row["PolicyID"],
        "ClaimID": row["ClaimID"],
        "Date": row["ClaimDate"].date(),
        "Reason": f"Claim {row['Claim_vs_Premium']:.1f}X Premium",
        "ClaimAmount": row["ClaimAmountKES"],
        "Risk": "MEDIUM"
    })
print("")

print("--- RULE 3: MULTIPLE CLAIMS SAME CUSTOMER ---")
claim_counts = df.groupby(["Customer","PolicyID"]).size().reset_index(name="Count")
multi = claim_counts[claim_counts["Count"] >= 2]

if len(multi) == 0:
    print("No multiple claims.")
else:
    for _, row in multi.iterrows():
        cust_claims = df[(df["Customer"]==row["Customer"]) & (df["PolicyID"]==row["PolicyID"])]
        total = cust_claims["ClaimAmountKES"].sum()
        print(f"FLAG: {row['Customer']} ({row['PolicyID']}) made {row['Count']} claims, Total KSh {total:,}")
        alerts.append({
            "Customer": row["Customer"],
            "PolicyID": row["PolicyID"],
            "ClaimID": "Multiple",
            "Date": "Multiple",
            "Reason": f"Multiple Claims - {row['Count']} times",
            "ClaimAmount": total,
            "Risk": "HIGH"
        })
print("")

print("--- RULE 4: VERY LARGE CLAIM > KSh 100,000 - MANAGER APPROVAL ---")
very_large = df[df["ClaimAmountKES"] > 100000]

if len(very_large) == 0:
    print("No very large claims.")
else:
    for _, row in very_large.iterrows():
        print(f"URGENT: {row['Customer']} claimed KSh {row['ClaimAmountKES']:,} for {row['ClaimType']} - CALL MANAGER NOW")
        alerts.append({
            "Customer": row["Customer"],
            "PolicyID": row["PolicyID"],
            "ClaimID": row["ClaimID"],
            "Date": row["ClaimDate"].date(),
            "Reason": "Very Large Claim > 100,000",
            "ClaimAmount": row["ClaimAmountKES"],
            "Risk": "CRITICAL"
        })
print("")

print("--- RULE 5: SAME HOSPITAL / GARAGE PATTERN - COLLUSION CHECK ---")
place_counts = df.groupby("Hospital_Garage").agg(
    Claims=("ClaimID","count"),
    Total_Claimed=("ClaimAmountKES","sum"),
    Avg_Claim=("ClaimAmountKES","mean")
).sort_values("Claims", ascending=False)
print(place_counts)
print("")

for place, row in place_counts.iterrows():
    if row["Claims"] >= 3:
        print(f"FLAG: {place} has {int(row['Claims'])} claims - Check if hospital/garage is colluding with customers")
        alerts.append({
            "Customer": "Multiple - Check " + place,
            "PolicyID": "Multiple",
            "ClaimID": "Multiple",
            "Date": "Multiple",
            "Reason": f"Suspicious Location - {int(row['Claims'])} claims from same place",
            "ClaimAmount": row["Total_Claimed"],
            "Risk": "MEDIUM"
        })
print("")

print("--- RULE 6: LOSS RATIO BY PRODUCT - PROFITABILITY ---")
premium_by_product = policies.groupby("Product")["PremiumKES"].sum()
claims_by_product = df.groupby("Product")["ClaimAmountKES"].sum()

loss_ratio = pd.DataFrame({
    "Total_Premium": premium_by_product,
    "Total_Claims": claims_by_product
}).fillna(0)
loss_ratio["Loss_Ratio_%"] = (loss_ratio["Total_Claims"] / loss_ratio["Total_Premium"] * 100).round(1)
loss_ratio["Profit_KES"] = loss_ratio["Total_Premium"] - loss_ratio["Total_Claims"]
loss_ratio["Verdict"] = loss_ratio["Loss_Ratio_%"].apply(
    lambda x: "PROFITABLE ✅" if x < 60 else ("WATCH ⚠️" if x <= 100 else "LOSING MONEY 🛑 - INCREASE PREMIUM OR STOP SELLING")
)
print(loss_ratio.sort_values("Loss_Ratio_%", ascending=False))
print("")

print("--- RULE 7: WHICH CHANNEL / AGENT IS BEST? ---")

channel_stats = policies.merge(claims.groupby("PolicyID")["ClaimAmountKES"].sum().reset_index(), on="PolicyID", how="left").fillna(0)
channel_summary = channel_stats.groupby("Channel").agg(
    Policies_Sold=("PolicyID","count"),
    Premium=("PremiumKES","sum"),
    Claims_Paid=("ClaimAmountKES","sum")
)
channel_summary["Loss_Ratio_%"] = (channel_summary["Claims_Paid"] / channel_summary["Premium"] * 100).round(1)
print("BY CHANNEL:")
print(channel_summary)
print("")
print("BY AGENT:")
print(policies.groupby("Agent")["PremiumKES"].agg(["count","sum"]))
print("")

print("=" * 65)
print("FINAL INSURTECH FRAUD REPORT")
print("=" * 65)

if len(alerts) == 0:
    print("No fraud alerts. All claims look clean.")
else:
    alerts_df = pd.DataFrame(alerts)
    print(f"Total Alerts: {len(alerts_df)}")
    print("")
    print(alerts_df.sort_values("Risk", ascending=False))
    print("")
    print("Risk Levels:")
    print(f"CRITICAL: {(alerts_df['Risk']=='CRITICAL').sum()} - Act NOW, Call Manager")
    print(f"HIGH: {(alerts_df['Risk']=='HIGH').sum()} - Investigate Today")
    print(f"MEDIUM: {(alerts_df['Risk']=='MEDIUM').sum()} - Review This Week")
    print("")
    # Save for manager
    alerts_df.to_excel("insurtech-fraud-alerts.xlsx", index=False)
    df.to_excel("insurtech-all-claims.xlsx", index=False)
    loss_ratio.to_excel("insurtech-loss-ratio.xlsx")
    print("Saved: insurtech-fraud-alerts.xlsx")
    print("Saved: insurtech-all-claims.xlsx")
    print("Saved: insurtech-loss-ratio.xlsx")
    print("Give insurtech-fraud-alerts.xlsx to your Claims Manager.")

print("")
print("Key Insight for Interview:")
print("In Kenya, Insurtech wins when Loss Ratio < 60% and claims are paid fast via M-Pesa.")
print("Fraud is biggest cost: early claims + same garage pattern = check first.")
print("")
