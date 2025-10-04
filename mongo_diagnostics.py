from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
import ssl

SUPA_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1lZWJpaWV6YmJib3h6a25iY3lqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NDA2NzM1NDQsImV4cCI6MjA1NjI0OTU0NH0.UJxE0IpdUvczYebtDEUvTlhUo73v0-IPeqL7Jo25Vvk"
SUPA_URL = "https://meebiiezbbboxzknbcyj.supabase.co"

# Original URI with X.509 authentication
MONGO_URI_X509 = "mongodb+srv://smarthub.gbdlpxs.mongodb.net/?authSource=%24external&authMechanism=MONGODB-X509&retryWrites=true&w=majority&appName=Smarthub"

# Alternative URIs to try (you may need to provide username/password)
MONGO_URI_BASIC = "mongodb+srv://smarthub.gbdlpxs.mongodb.net/?retryWrites=true&w=majority&appName=Smarthub"

def test_connection(uri, description):
    """Test connection with a specific URI"""
    print(f"\n{'='*60}")
    print(f"TESTING: {description}")
    print(f"URI: {uri}")
    print('='*60)
    
    client = None
    try:
        # Try different connection options
        connection_options = [
            {"tlsAllowInvalidCertificates": True},
            {"tls": False},
            {},
            {"ssl": False}
        ]
        
        for i, options in enumerate(connection_options):
            try:
                print(f"\nAttempt {i+1} with options: {options}")
                client = MongoClient(uri, **options)
                
                # Test the connection
                client.admin.command('ismaster')
                print("✓ Connection successful!")
                
                # List databases
                db_list = client.list_database_names()
                print(f"Available databases: {db_list}")
                
                # If Smarthub database exists, explore it
                if 'Smarthub' in db_list:
                    db = client.Smarthub
                    collection_list = db.list_collection_names()
                    print(f"Collections in Smarthub: {collection_list}")
                    
                    # Display documents from each collection
                    for collection_name in collection_list:
                        collection = db[collection_name]
                        doc_count = collection.count_documents({})
                        print(f"\nCollection '{collection_name}': {doc_count} documents")
                        
                        if doc_count > 0:
                            # Show first few documents
                            limit = min(5, doc_count)
                            documents = list(collection.find().limit(limit))
                            for j, doc in enumerate(documents, 1):
                                print(f"  Document {j}:")
                                for key, value in doc.items():
                                    print(f"    {key}: {value}")
                                print()
                            
                            if doc_count > 5:
                                print(f"    ... and {doc_count - 5} more documents")
                
                return True
                
            except Exception as e:
                print(f"❌ Attempt {i+1} failed: {e}")
                continue
            
            finally:
                if client:
                    try:
                        client.close()
                    except:
                        pass
    
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
    
    return False

def main():
    print("MongoDB Connection Diagnostics")
    print("="*60)
    
    # Test different connection methods
    success = False
    
    # Test 1: Original X.509 URI
    if test_connection(MONGO_URI_X509, "X.509 Certificate Authentication"):
        success = True
    
    # Test 2: Basic connection (no auth mechanism specified)
    if not success and test_connection(MONGO_URI_BASIC, "Basic Connection (no auth mechanism)"):
        success = True
    
    # Test 3: Manual authentication prompt
    if not success:
        print("\n" + "="*60)
        print("MANUAL CONNECTION ATTEMPT")
        print("="*60)
        print("The automatic connection attempts failed.")
        print("This MongoDB cluster requires X.509 certificate authentication.")
        print("\nTo connect successfully, you need:")
        print("1. A valid X.509 client certificate file (.pem)")
        print("2. The certificate key file (if separate)")
        print("3. Proper configuration in your connection string")
        print("\nExample connection string with certificate:")
        print("mongodb+srv://smarthub.gbdlpxs.mongodb.net/?authSource=%24external&authMechanism=MONGODB-X509&tlsCertificateKeyFile=/path/to/client.pem")
        
        # Ask user if they have certificate files
        print("\nIf you have certificate files available, please:")
        print("1. Place them in your project directory")
        print("2. Update the connection string to include the certificate path")
        print("3. Re-run this script")
    
    if success:
        print("\n✅ Successfully retrieved and displayed MongoDB documents!")
    else:
        print("\n❌ Unable to connect to MongoDB. Certificate authentication is required.")

if __name__ == "__main__":
    main()