def decode(records):
    row = ""
    for bits in records:
        color = bits[0]
        count = int(bits[1:], 2)
        row += color * count
    return row


records = ["0101", "1100", "0011"]
original = "000001111000"
result = decode(records)
print("Row:", result)
print("Match:", result == original)
print("Bits:", 4 * len(records))
