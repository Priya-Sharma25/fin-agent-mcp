from mcp_code_server import execute_python_code

def test_code_execution():
    print("Test 1: Basic Math")
    code1 = "print(2 + 2)"
    print(execute_python_code(code1))
    
    print("\nTest 2: Pandas DataFrame")
    code2 = """
df = pd.DataFrame({'A': [1, 2, 3], 'B': [4, 5, 6]})
print(df.mean())
    """
    print(execute_python_code(code2))

    print("\nTest 3: Numpy Array")
    code3 = """
arr = np.array([10, 20, 30])
print(np.sum(arr))
    """
    print(execute_python_code(code3))
    
    print("\nTest 4: Error Handling")
    code4 = """
print(1 / 0)
    """
    print(execute_python_code(code4))

if __name__ == "__main__":
    test_code_execution()
