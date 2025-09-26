import pandas as pd

apps_df = pd.read_csv('googleplaystore.csv')
reviews_df = pd.read_csv('googleplaystore_user_reviews.csv')

apps_df = apps_df.drop_duplicates(subset='App')
reviews_df = reviews_df.drop_duplicates()

apps_df['Rating'] = apps_df['Rating'].fillna(apps_df['Rating'].median())
apps_df['Type'] = apps_df['Type'].fillna(apps_df['Type'].mode()[0])
apps_df['Content Rating'] = apps_df['Content Rating'].fillna(apps_df['Content Rating'].mode()[0])
apps_df['Current Ver'] = apps_df['Current Ver'].fillna('Unknown')
apps_df['Android Ver'] = apps_df['Android Ver'].fillna('Unknown')


apps_df = apps_df[apps_df['Price'] != 'Everyone']

apps_df['Price'] = apps_df['Price'].replace('Free', '0')
apps_df['Price'] = apps_df['Price'].str.replace('$','', regex=False).astype(float)
apps_df['Installs'] = apps_df['Installs'].str.replace('[+,]', '', regex=True).astype(float)

def size_to_kb(size):
    if size == 'Varies with device' or pd.isnull(size):
        return None
    elif 'M' in size:
        return float(size.replace('M',''))*1024
    elif 'k' in size:
        return float(size.replace('k',''))
    else:
        return None

apps_df['Size'] = apps_df['Size'].apply(size_to_kb)


reviews_df = reviews_df.dropna(subset=['Translated_Review'])
merged_df = reviews_df.merge(apps_df, on='App', how='left')
apps_df.to_csv('googleplaystore_cleaned.csv', index=False)
merged_df.to_csv('googleplaystore_reviews_cleaned.csv', index=False)

print("Cleaning completed!")
print("Cleaned app metadata saved as 'googleplaystore_cleaned.csv'")
print("Cleaned reviews merged with app info saved as 'googleplaystore_reviews_cleaned.csv'")

reviews_df = reviews_df.dropna(subset=['Translated_Review'])
combined_df = reviews_df.merge(apps_df, on='App', how='left')
combined_df.to_csv('googleplaystore_combined_cleaned.csv', index=False)

print("Combined clean dataset saved as 'googleplaystore_combined_cleaned.csv'")