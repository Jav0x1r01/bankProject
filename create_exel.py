



# Foydalanish misoli:
data = [
    ["Oy", "Savdo", "Foyda"],
    ["Yanvar", 100, 30],
    ["Fevral", 120, 40],
    ["Mart", 90, 25]
]

# LineChart yoki BarChart tanlash mumkin
create_excel_with_chart(
    data=data,
    chart_type=LineChart,  # yoki BarChart
    chart_title="Savdo va Foyda",
    filename="universal_savdo.xlsx",
    x_axis="Oy",
    y_axis="Qiymat"
)