
## What Is This Project?

In Kenya, many people don't trust insurance because claims are slow and fraud makes premiums expensive.

I built this project to solve that problem.

This is a **Python Claims Fraud Detector** that mimics what companies like PULA, Turaco, and CarePay do:
- It checks if a claim is fake
- It checks if a product is making profit or losing money
- It checks if a hospital/garage is colluding with customers
- It creates a clean report for a Claims Manager

It turns insurance from paperwork into data.

---

##  Problem I Am Solving

| Problem in Kenya | My Solution |
| :--- | :--- |
| People buy insurance AFTER accident then claim | Rule 1: Flag claims < 14 days after policy |
| Pay KSh 500, claim KSh 12,000 | Rule 2: Flag claims > 5X premium |
| Same person claims 3x in a month | Rule 3: Flag multiple claims |
| Fake garages / hospitals inflate bills | Rule 5: Flag same location with many claims |
| Company doesn't know which product loses money | Rule 6: Loss Ratio by Product |

##  How To Run It

1. Download this folder
2. Open terminal / VS Code
3. Run:
pip install pandas openpyxl
python insurtech_detector.py
4.print full report 
