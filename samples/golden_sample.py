def calc(l):
    t = 0
    for i in range(1, len(l)):
        t = t + l[i]
    avg = t / len(l)
    return avg

def divide(a, b):
    return a / b

def run(expr):
    return eval(expr)

data = []
print(calc(data))
print(divide(10, 0))
print(run(input("Enter expression: ")))
