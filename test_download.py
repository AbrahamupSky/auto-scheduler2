import streamlit as st
import pandas as pd

st.title("Download Test")

# Test simple download
test_data = pd.DataFrame({
    'Name': ['Test 1', 'Test 2'],
    'Value': [1, 2]
})

csv_data = test_data.to_csv(index=False)

st.download_button(
    label="Test Download",
    data=csv_data,
    file_name="test.csv",
    mime="text/csv"
)

st.write("If the download button appears above, the functionality is working.")