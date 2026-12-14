def count_rises(values):
    rises = 0
    for i in range(1, len(values)):
        if values[i] > values[i - 1]:
            rises += 1
    return rises


print("Original:  ", count_rises([4, 7, 7, 3, 6]))
print("Reordered: ", count_rises([3, 4, 6, 7, 7]))
print("Empty:     ", count_rises([]))
print("One value: ", count_rises([4]))
