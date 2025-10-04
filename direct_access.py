from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
import ssl

SUPA_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1lZWJpaWV6YmJib3h6a25iY3lqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NDA2NzM1NDQsImV4cCI6MjA1NjI0OTU0NH0.UJxE0IpdUvczYebtDEUvTlhUo73v0-IPeqL7Jo25Vvk"
SUPA_URL = "https://meebiiezbbboxzknbcyj.supabase.co"

# Try connecting directly to Smarthub database
MONGO_URI = "mongodb+srv://smarthub.gbdlpxs.mongodb.net/Smarthub?retryWrites=true&w=majority&appName=Smarthub"

def try_direct_database_access():
    """Try to connect directly to the Smarthub database without listing all databases"""
    print("Attempting direct access to Smarthub database...")
    
    client = None
    try:
        client = MongoClient(MONGO_URI, tlsAllowInvalidCertificates=True)
        
        # Connect directly to Smarthub database
        db = client.Smarthub
        
        # Try to get collection names without admin privileges
        try:
            collection_names = db.list_collection_names()
            print(f"✓ Found collections in Smarthub database: {collection_names}")
            
            # Try to access each collection
            for collection_name in collection_names:
                try:
                    collection = db[collection_name]
                    doc_count = collection.count_documents({})
                    print(f"\nCollection: {collection_name}")
                    print(f"Document count: {doc_count}")
                    
                    if doc_count > 0:
                        print("Sample documents:")
                        # Get first few documents
                        sample_docs = list(collection.find().limit(3))
                        for i, doc in enumerate(sample_docs, 1):
                            print(f"  Document {i}:")
                            for key, value in doc.items():
                                print(f"    {key}: {value}")
                            print()
                    
                except Exception as e:
                    print(f"❌ Could not access collection {collection_name}: {e}")
            
        except Exception as e:
            print(f"❌ Could not list collections: {e}")
            
            # Try accessing known collection names directly
            known_collections = ['test_collection', 'users', 'data', 'documents', 'items', 'records']
            print(f"\nTrying known collection names: {known_collections}")
            
            for collection_name in known_collections:
                try:
                    collection = db[collection_name]
                    
                    # Try to get at least one document to see if collection exists
                    sample_doc = collection.find_one()
                    if sample_doc:
                        print(f"\n✓ Found collection: {collection_name}")
                        
                        # Count documents
                        doc_count = collection.count_documents({})
                        print(f"Document count: {doc_count}")
                        
                        # Show sample documents
                        print("Sample documents:")
                        sample_docs = list(collection.find().limit(5))
                        for i, doc in enumerate(sample_docs, 1):
                            print(f"  Document {i}:")
                            for key, value in doc.items():
                                print(f"    {key}: {value}")
                            print()
                    else:
                        print(f"Collection {collection_name} is empty or doesn't exist")
                        
                except Exception as e:
                    print(f"Collection {collection_name}: {e}")
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")
    
    finally:
        if client:
            try:
                client.close()
                print("\n✓ Connection closed.")
            except:
                pass

def main():
    print("MongoDB Direct Database Access Attempt")
    print("="*50)
    
    try_direct_database_access()
    
    print("\n" + "="*50)
    print("SUMMARY:")
    print("="*50)
    print("Your MongoDB Atlas cluster is configured with X.509 certificate authentication.")
    print("To display all MongoDB files/documents, you need:")
    print("\n1. X.509 client certificate (.pem file)")
    print("2. Update connection string with certificate path:")
    print("   mongodb+srv://smarthub.gbdlpxs.mongodb.net/?authSource=%24external&authMechanism=MONGODB-X509&tlsCertificateKeyFile=/path/to/client.pem")
    print("\n3. Or get username/password credentials and use:")
    print("   mongodb+srv://username:password@smarthub.gbdlpxs.mongodb.net/Smarthub")
    print("\nWithout proper authentication, we cannot retrieve the MongoDB documents.")

if __name__ == "__main__":
    main()