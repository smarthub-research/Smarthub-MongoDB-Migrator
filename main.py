from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
import ssl
from supabase import create_client, Client
import json

import os
from dotenv import load_dotenv

load_dotenv()

# Load environment variables with validation
SUPA_KEY = os.getenv("SUPA_KEY")
if not SUPA_KEY:
    raise ValueError("SUPA_KEY environment variable is required")

# For data migration, you should use the SERVICE ROLE key instead of anon key to bypass RLS
# SUPA_SERVICE_KEY = "your_service_role_key_here"  # Uncomment and use this for migration
SUPA_URL = os.getenv("SUPA_URL")
if not SUPA_URL:
    raise ValueError("SUPA_URL environment variable is required")

SUPA_USER_ID = os.getenv("SUPA_USER_ID")
if not SUPA_USER_ID:
    raise ValueError("SUPA_USER_ID environment variable is required")

# Initialize Supabase client
# For migration, change SUPA_KEY to SUPA_SERVICE_KEY when you have it
supabase: Client = create_client(SUPA_URL, SUPA_KEY)

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("MONGO_URI environment variable is required")
CERT_FILE_PATH = os.getenv("CERT_FILE_PATH", "./X509-cert-6496092972949109862.pem")

# Writes the data to the test_info table in supabase
def write_test_info(data: dict):
    """
    Write test info data to Supabase test_info table
    Returns True if successful, False otherwise
    """
    try:
        print('Writing test info to Supabase...')
        print(f"  Test name: {data.get('test_name', 'N/A')}")
        print(f"  User ID: {data.get('recorded_by_user_id', 'N/A')}")
        print(f"  Test file ID: {data.get('test_file_id', 'N/A')}")
        print(f"  Comments: {data.get('comments', 'N/A')[:100]}..." if len(str(data.get('comments', ''))) > 100 else f"  Comments: {data.get('comments', 'N/A')}")
        
        # Insert the data into test_info table
        result = supabase.table('test_info').insert(data).execute()
        
        if result.data and len(result.data) > 0:
            test_info_id = result.data[0]['id']
            print(f"  ✓ Successfully created test_info with ID: {test_info_id}")
            return True
        else:
            print("  ❌ Failed to create test_info - no data returned")
            return False
            
    except Exception as e:
        print(f"  ❌ Error writing test info to Supabase: {e}")
        return False

def test_supabase_connection():
    """
    Test the Supabase connection and verify table access
    """
    try:
        print("Testing Supabase connection...")
        
        # Test connection by checking if we can access the tables
        test_files_result = supabase.table('test_files').select('id').limit(1).execute()
        test_info_result = supabase.table('test_info').select('id').limit(1).execute()
        
        print("✓ Successfully connected to Supabase!")
        print("✓ Can access test_files table")
        print("✓ Can access test_info table")
        
        # Test if we can insert (this will help identify RLS issues)
        print("Testing insert permissions...")
        try:
            # Try a small test insert to see if RLS blocks us
            test_data = {
                'timeStamp': ['1000'],
                'displacement': ['0'],
                'velocity': ['0'],
                'heading': ['0'],
                'trajectory_x': ['0'],
                'trajectory_y': ['0'],
                'gyro_left': [[0, 0, 0, 0]],
                'gyro_right': [[0, 0, 0, 0]],
                'accel_left': [[0, 0, 0, 0]],
                'accel_right': [[0, 0, 0, 0]],
                'distance': None
            }
            
            # This should fail with RLS if using anon key
            result = supabase.table('test_files').insert(test_data).execute()
            print("✓ Insert test successful - no RLS issues")
            
            # Clean up the test record
            if result.data and len(result.data) > 0:
                test_id = result.data[0]['id']
                supabase.table('test_files').delete().eq('id', test_id).execute()
                print("✓ Test record cleaned up")
                
        except Exception as e:
            if 'row-level security policy' in str(e):
                print("⚠️  RLS (Row Level Security) is blocking inserts")
                print("   You need to either:")
                print("   1. Use a SERVICE ROLE key instead of anon key")
                print("   2. Configure RLS policies to allow your user to insert")
                print("   3. Temporarily disable RLS for migration")
                return False
            else:
                print(f"❌ Insert test failed: {e}")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to connect to Supabase: {e}")
        print("Please check your Supabase URL and API key.")
        return False

def transform_mongo_to_supabase_test_file(mongo_doc):
    """
    Transform MongoDB document to Supabase test_files table format
    
    MongoDB format has:
    - elapsed_time_s: list of timestamps
    - displacement_m: list of displacement values
    - velocity: list of velocity values (if exists) 
    - heading_deg: list of heading values
    - traj_x: list of trajectory x values
    - traj_y: list of trajectory y values
    - gyro_left: list of gyroscope left values
    - gyro_right: list of gyroscope right values
    - accel_left: list of accelerometer left values
    - accel_right: list of accelerometer right values
    
    Supabase expects:
    - timeStamp: array of strings
    - displacement: array of strings
    - velocity: array of strings
    - heading: array of strings
    - trajectory_x: array of strings
    - trajectory_y: array of strings
    - gyro_left: array of arrays (4-element arrays)
    - gyro_right: array of arrays (4-element arrays)
    - accel_left: array of arrays (4-element arrays)
    - accel_right: array of arrays (4-element arrays)
    """
    
    # Convert elapsed_time_s to timeStamp (convert to milliseconds and stringify)
    timeStamp = []
    if 'elapsed_time_s' in mongo_doc and mongo_doc['elapsed_time_s']:
        timeStamp = [str(int(t * 1000)) for t in mongo_doc['elapsed_time_s']]
    
    # Convert displacement_m to displacement (stringify)
    displacement = []
    if 'displacement_m' in mongo_doc and mongo_doc['displacement_m']:
        displacement = [str(d) for d in mongo_doc['displacement_m']]
    
    # Convert velocity if exists, otherwise create zeros
    velocity = []
    if 'velocity' in mongo_doc and mongo_doc['velocity']:
        velocity = [str(v) for v in mongo_doc['velocity']]
    elif len(timeStamp) > 0:
        # If no velocity data, create zeros matching timeStamp length
        velocity = ["0"] * len(timeStamp)
    
    # Convert heading_deg to heading (stringify)
    heading = []
    if 'heading_deg' in mongo_doc and mongo_doc['heading_deg']:
        heading = [str(h) for h in mongo_doc['heading_deg']]
    
    # Convert trajectory data
    trajectory_x = []
    if 'traj_x' in mongo_doc and mongo_doc['traj_x']:
        trajectory_x = [str(x) for x in mongo_doc['traj_x']]
    
    trajectory_y = []
    if 'traj_y' in mongo_doc and mongo_doc['traj_y']:
        trajectory_y = [str(y) for y in mongo_doc['traj_y']]
    
    # Convert gyro data - MongoDB has sequential values, group into 4-element arrays
    gyro_left = []
    if 'gyro_left' in mongo_doc and mongo_doc['gyro_left']:
        data = mongo_doc['gyro_left']
        # Group every 4 consecutive values into arrays
        gyro_left = [data[i:i+4] for i in range(0, len(data), 4) if i+3 < len(data)]
    
    gyro_right = []
    if 'gyro_right' in mongo_doc and mongo_doc['gyro_right']:
        data = mongo_doc['gyro_right']
        # Group every 4 consecutive values into arrays
        gyro_right = [data[i:i+4] for i in range(0, len(data), 4) if i+3 < len(data)]
    
    # Convert accelerometer data - MongoDB has sequential values, group into 4-element arrays
    accel_left = []
    if 'accel_left' in mongo_doc and mongo_doc['accel_left']:
        data = mongo_doc['accel_left']
        # Group every 4 consecutive values into arrays
        accel_left = [data[i:i+4] for i in range(0, len(data), 4) if i+3 < len(data)]
    
    accel_right = []
    if 'accel_right' in mongo_doc and mongo_doc['accel_right']:
        data = mongo_doc['accel_right']
        # Group every 4 consecutive values into arrays
        accel_right = [data[i:i+4] for i in range(0, len(data), 4) if i+3 < len(data)]
    
    return {
        'timeStamp': timeStamp,
        'displacement': displacement,
        'velocity': velocity,
        'heading': heading,
        'trajectory_x': trajectory_x,
        'trajectory_y': trajectory_y,
        'gyro_left': gyro_left,
        'gyro_right': gyro_right,
        'accel_left': accel_left,
        'accel_right': accel_right,
        'distance': None  # MongoDB has distance_m but Supabase example shows null
    }

def transform_mongo_to_supabase_test_info(mongo_doc):
    """
    Transform MongoDB document to Supabase test_info table format
    
    MongoDB format has:
    - user_id: string
    - test_name: string  
    - additional_notes: string
    - _id: timestamp string (can be used for comments)
    
    Supabase expects:
    - recorded_by_user_id: UUID string
    - test_name: string
    - test_file_id: integer (to be filled after test_file is created)
    - comments: string
    """
    
    return {
        'recorded_by_user_id': SUPA_USER_ID,  # Use the predefined Supabase user ID
        'test_name': mongo_doc.get('test_name', ''),
        'created_at': mongo_doc.get('_id', ''),
        'test_file_id': None,  # This will be filled after creating the test_file
        'comments': mongo_doc.get('additional_notes', '')
    }

# Writes the data to the test_files table in supabase and returns the id of the file to pass to write_test_info
def write_test_file(data: dict):
    """
    Write test file data to Supabase test_files table
    Returns the ID of the created record
    """
    try:
        print('Writing test file to Supabase...')
        
        # Insert the data into test_files table
        result = supabase.table('test_files').insert(data).execute()
        
        if result.data and len(result.data) > 0:
            test_file_id = result.data[0]['id']
            print(f"  ✓ Successfully created test_file with ID: {test_file_id}")
            return test_file_id
        else:
            print("  ❌ Failed to create test_file - no data returned")
            return None
            
    except Exception as e:
        print(f"  ❌ Error writing test file to Supabase: {e}")
        return None


def main():
    client = None
    try:
        # Test Supabase connection first
        print("Step 1: Testing Supabase connection...")
        if not test_supabase_connection():
            print("❌ Cannot proceed without Supabase connection. Exiting.")
            return
        
        print("\nStep 2: Connecting to MongoDB...")
        print("Attempting to connect to MongoDB with X.509 certificate...")
        print(f"Certificate: {CERT_FILE_PATH}")
        print(f"URI: {MONGO_URI}")
        
        # Connect using the X.509 certificate
        client = MongoClient(
            MONGO_URI,
            tls=True,
            tlsCertificateKeyFile=CERT_FILE_PATH
        )
        
        # Test the connection
        client.admin.command('ismaster')
        print("✓ Successfully connected to MongoDB!")
        
        # List all databases
        print("\nAvailable databases:")
        db_list = client.list_database_names()
        for db_name in db_list:
            print(f"  - {db_name}")
        
        # Connect to the Smarthub database
        db = client.Smarthub
        print(f"\nConnected to database: Smarthub")
        
        # List all collections in the Smarthub database
        print("\nAvailable collections:")
        collection_list = db.list_collection_names()
        for collection_name in collection_list:
            print(f"  - {collection_name}")
        
        # Focus only on test_collection for Supabase migration
        print("\n" + "="*60)
        print("DISPLAYING test_collection DOCUMENTS FOR SUPABASE MIGRATION:")
        print("="*60)
        
        if 'test_collection' in collection_list:
            test_collection = db.test_collection
            doc_count = test_collection.count_documents({})
            
            print(f"\nCollection: test_collection")
            print(f"Document count: {doc_count}")
            print("-" * 40)
            
            if doc_count > 0:
                documents = list(test_collection.find())
                
                # Show first few documents with transformation
                for i, doc in enumerate(documents[:3], 1):  # Show first 3 transformed documents
                    print(f"\nDocument {i} ORIGINAL FORMAT:")
                    print(f"  _id: {doc.get('_id')}")
                    print(f"  user_id: {doc.get('user_id')}")
                    print(f"  test_name: {doc.get('test_name')}")
                    print(f"  additional_notes: {doc.get('additional_notes')}")
                    
                    # Show array lengths for the original data
                    for key in ['elapsed_time_s', 'gyro_right', 'gyro_left', 'accel_right', 'accel_left', 
                               'distance_m', 'heading_deg', 'displacement_m', 'traj_x', 'traj_y']:
                        if key in doc and isinstance(doc[key], list):
                            print(f"  {key}: {len(doc[key])} items")
                    
                    print(f"\nDocument {i} TRANSFORMED FOR SUPABASE:")
                    
                    # Transform for test_files table
                    test_file_data = transform_mongo_to_supabase_test_file(doc)
                    print("  TEST_FILES format:")
                    for key, value in test_file_data.items():
                        if isinstance(value, list) and len(value) > 0:
                            if key in ['gyro_left', 'gyro_right', 'accel_left', 'accel_right']:
                                print(f"    {key}: {len(value)} 4-element arrays (first: {value[0] if value else 'None'})")
                            else:
                                print(f"    {key}: {len(value)} items (first: {value[0] if value else 'None'})")
                        else:
                            print(f"    {key}: {value}")
                    
                    # Transform for test_info table
                    test_info_data = transform_mongo_to_supabase_test_info(doc)
                    print("  TEST_INFO format:")
                    for key, value in test_info_data.items():
                        print(f"    {key}: {value}")
                    
                    print("-" * 40)
                
                # Test single document transformation first
                print(f"\nTEST MIGRATION - SINGLE DOCUMENT:")
                print("=" * 60)
                
                test_single = input("Do you want to test the transformation on just the first document? (y/N): ")
                if test_single.lower() == 'y':
                    print("\nTesting transformation and migration on first document...")
                    first_doc = documents[0]
                    
                    try:
                        print(f"Processing test document: {first_doc.get('_id')}")
                        
                        # Transform and write to test_files
                        test_file_data = transform_mongo_to_supabase_test_file(first_doc)
                        print(f"Transformed test_file data (gyro_left has {len(test_file_data['gyro_left'])} arrays)")
                        if test_file_data['gyro_left']:
                            print(f"First gyro_left array: {test_file_data['gyro_left'][0]}")
                            print(f"Second gyro_left array: {test_file_data['gyro_left'][1] if len(test_file_data['gyro_left']) > 1 else 'N/A'}")
                        
                        test_file_id = write_test_file(test_file_data)
                        
                        if test_file_id is None:
                            print("❌ Test failed - could not create test_file")
                            return
                        
                        # Transform and write to test_info
                        test_info_data = transform_mongo_to_supabase_test_info(first_doc)
                        test_info_data['test_file_id'] = test_file_id
                        
                        if write_test_info(test_info_data):
                            print("✅ Test migration successful!")
                            print(f"Created test_file with ID: {test_file_id}")
                        else:
                            print("❌ Test failed - could not create test_info")
                        
                        # Ask if user wants to continue with full migration
                        continue_full = input("\nTest successful! Do you want to continue with full migration? (y/N): ")
                        if continue_full.lower() != 'y':
                            print("Full migration cancelled by user.")
                            return
                        
                    except Exception as e:
                        print(f"❌ Test migration failed: {e}")
                        return
                
                # Migration options
                print(f"\nMIGRATION OPTIONS:")
                print("=" * 60)
                print("1. Migrate ALL documents")
                print("2. Migrate specific test by name")
                print("3. Cancel migration")
                
                choice = input("\nSelect an option (1-3): ").strip()
                
                if choice == '1':
                    # Ask for confirmation before proceeding with full migration
                    proceed = input(f"Do you want to proceed with migrating ALL {doc_count} documents to Supabase? (y/N): ")
                    if proceed.lower() != 'y':
                        print("Migration cancelled by user.")
                        return
                elif choice == '2':
                    print("\nSwitching to selective migration mode...")
                    migrate_specific_test()
                    return
                else:
                    print("Migration cancelled by user.")
                    return
                
                success_count = 0
                failed_docs = []
                
                for i, doc in enumerate(documents, 1):
                    try:
                        print(f"\nProcessing document {i}/{doc_count}: {doc.get('_id')}")
                        
                        # Transform and write to test_files
                        test_file_data = transform_mongo_to_supabase_test_file(doc)
                        test_file_id = write_test_file(test_file_data)
                        
                        if test_file_id is None:
                            failed_docs.append({'doc_id': doc.get('_id'), 'error': 'Failed to create test_file'})
                            continue
                        
                        # Transform and write to test_info
                        test_info_data = transform_mongo_to_supabase_test_info(doc)
                        test_info_data['test_file_id'] = test_file_id
                        
                        if write_test_info(test_info_data):
                            success_count += 1
                            print(f"  ✓ Successfully processed document {i}")
                        else:
                            failed_docs.append({'doc_id': doc.get('_id'), 'error': 'Failed to create test_info'})
                        
                    except Exception as e:
                        error_msg = f"Error processing document {i}: {e}"
                        print(f"  ❌ {error_msg}")
                        failed_docs.append({'doc_id': doc.get('_id'), 'error': error_msg})
                
                print("\n" + "=" * 60)
                print(f"MIGRATION SUMMARY:")
                print(f"  Total documents: {doc_count}")
                print(f"  Successfully migrated: {success_count}")
                print(f"  Failed: {doc_count - success_count}")
                
                if failed_docs:
                    print(f"\nFAILED DOCUMENTS:")
                    for failed_doc in failed_docs:
                        print(f"  - {failed_doc['doc_id']}: {failed_doc['error']}")
                
                print("=" * 60)
            else:
                print("  (No documents found)")
        else:
            print("❌ test_collection not found in the database!")
            print(f"Available collections: {collection_list}")
        
    except ConnectionFailure as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        print("\nThis might be due to:")
        print("1. Network connectivity issues")
        print("2. Invalid connection string")
        print("3. Certificate file issues")
        
    except OperationFailure as e:
        print(f"❌ MongoDB operation failed: {e}")
        print("\nThis is likely due to:")
        print("1. Invalid certificate file")
        print("2. Certificate not authorized for this cluster")
        print("3. Insufficient permissions")
        
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")
        print("Certificate file path:", CERT_FILE_PATH)
        import os
        if os.path.exists(CERT_FILE_PATH):
            print("✓ Certificate file exists")
        else:
            print("❌ Certificate file not found")
    
    finally:
        if client:
            try:
                client.close()
                print("\n✓ MongoDB connection closed.")
            except:
                pass

def migrate_specific_test(test_name_filter=None):
    """
    Migrate specific MongoDB documents based on test name filter
    """
    client = None
    try:
        print("Migrating specific test(s)...")
        print("Connecting to MongoDB...")
        
        client = MongoClient(
            MONGO_URI,
            tls=True,
            tlsCertificateKeyFile=CERT_FILE_PATH
        )
        
        client.admin.command('ismaster')
        print("✓ Successfully connected to MongoDB!")
        
        db = client.Smarthub
        test_collection = db.test_collection
        
        # If no filter provided, ask user to select
        if not test_name_filter:
            # First, show available test names
            print("\nAvailable test names in the database:")
            pipeline = [
                {"$group": {"_id": "$test_name", "count": {"$sum": 1}}},
                {"$sort": {"_id": 1}}
            ]
            test_names = list(test_collection.aggregate(pipeline))
            
            if not test_names:
                print("❌ No test documents found in the database")
                return
            
            for i, test_info in enumerate(test_names, 1):
                print(f"  {i}. {test_info['_id']} ({test_info['count']} document(s))")
            
            # Get user selection
            print("\nOptions:")
            print("  - Enter a number to select a specific test name")
            print("  - Enter 'all' to migrate all tests")
            print("  - Enter a custom test name to search for")
            
            selection = input("\nYour choice: ").strip()
            
            if selection.lower() == 'all':
                test_name_filter = None
            elif selection.isdigit():
                index = int(selection) - 1
                if 0 <= index < len(test_names):
                    test_name_filter = test_names[index]['_id']
                else:
                    print("❌ Invalid selection number")
                    return
            else:
                test_name_filter = selection
        
        # Build query
        query = {}
        if test_name_filter:
            query['test_name'] = test_name_filter
            print(f"\nSearching for documents with test_name: '{test_name_filter}'")
        else:
            print("\nMigrating ALL documents")
        
        # Find matching documents
        matching_docs = list(test_collection.find(query))
        doc_count = len(matching_docs)
        
        if doc_count == 0:
            print(f"❌ No documents found matching the criteria")
            if test_name_filter:
                print(f"   Test name '{test_name_filter}' not found in database")
            return
        
        print(f"\nFound {doc_count} matching document(s):")
        for i, doc in enumerate(matching_docs, 1):
            print(f"  {i}. ID: {doc.get('_id')}, Test: {doc.get('test_name')}, User: {doc.get('user_id')}")
        
        # Test Supabase connection
        print("\nTesting Supabase connection...")
        if not test_supabase_connection():
            print("❌ Cannot proceed without Supabase connection. Exiting.")
            return
        
        # Confirm migration
        confirm = input(f"\nDo you want to migrate these {doc_count} document(s) to Supabase? (y/N): ")
        if confirm.lower() != 'y':
            print("Migration cancelled by user.")
            return
        
        # Migrate documents
        print(f"\nStarting migration of {doc_count} document(s)...")
        print("=" * 60)
        
        success_count = 0
        failed_docs = []
        
        for i, doc in enumerate(matching_docs, 1):
            try:
                print(f"\nProcessing document {i}/{doc_count}:")
                print(f"  ID: {doc.get('_id')}")
                print(f"  Test name: {doc.get('test_name')}")
                print(f"  User ID: {doc.get('user_id')}")
                
                # Transform and write to test_files
                test_file_data = transform_mongo_to_supabase_test_file(doc)
                test_file_id = write_test_file(test_file_data)
                
                if test_file_id is None:
                    failed_docs.append({'doc_id': doc.get('_id'), 'test_name': doc.get('test_name'), 'error': 'Failed to create test_file'})
                    continue
                
                # Transform and write to test_info
                test_info_data = transform_mongo_to_supabase_test_info(doc)
                test_info_data['test_file_id'] = test_file_id
                
                if write_test_info(test_info_data):
                    success_count += 1
                    print(f"  ✓ Successfully migrated document {i} (test_file_id: {test_file_id})")
                else:
                    failed_docs.append({'doc_id': doc.get('_id'), 'test_name': doc.get('test_name'), 'error': 'Failed to create test_info'})
                
            except Exception as e:
                error_msg = f"Error processing document {i}: {e}"
                print(f"  ❌ {error_msg}")
                failed_docs.append({'doc_id': doc.get('_id'), 'test_name': doc.get('test_name'), 'error': error_msg})
        
        # Migration summary
        print("\n" + "=" * 60)
        print(f"MIGRATION SUMMARY:")
        print(f"  Total documents processed: {doc_count}")
        print(f"  Successfully migrated: {success_count}")
        print(f"  Failed: {doc_count - success_count}")
        
        if test_name_filter:
            print(f"  Filter applied: test_name = '{test_name_filter}'")
        
        if failed_docs:
            print(f"\nFAILED DOCUMENTS:")
            for failed_doc in failed_docs:
                print(f"  - {failed_doc['doc_id']} ('{failed_doc['test_name']}'): {failed_doc['error']}")
        
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
    finally:
        if client:
            client.close()
            print("\n✓ MongoDB connection closed.")

def test_single_document():
    """
    Test the transformation and migration process on a single MongoDB document
    """
    client = None
    try:
        print("Testing single document transformation...")
        print("Connecting to MongoDB...")
        
        client = MongoClient(
            MONGO_URI,
            tls=True,
            tlsCertificateKeyFile=CERT_FILE_PATH
        )
        
        client.admin.command('ismaster')
        db = client.Smarthub
        test_collection = db.test_collection
        
        # Get the first document
        doc = test_collection.find_one()
        if not doc:
            print("❌ No documents found in test_collection")
            return
        
        print(f"Found document: {doc.get('_id')}")
        
        # Show original data structure
        print("\nORIGINAL MONGODB DATA:")
        for key in ['gyro_left', 'gyro_right', 'accel_left', 'accel_right']:
            if key in doc and isinstance(doc[key], list):
                data = doc[key]
                print(f"  {key}: {len(data)} values")
                if len(data) >= 8:
                    print(f"    First 8 values: {data[:8]}")
                else:
                    print(f"    All values: {data}")
        
        # Transform the document
        print("\nTRANSFORMED DATA:")
        test_file_data = transform_mongo_to_supabase_test_file(doc)
        
        for key in ['gyro_left', 'gyro_right', 'accel_left', 'accel_right']:
            if key in test_file_data and test_file_data[key]:
                arrays = test_file_data[key]
                print(f"  {key}: {len(arrays)} 4-element arrays")
                if len(arrays) >= 2:
                    print(f"    First array: {arrays[0]}")
                    print(f"    Second array: {arrays[1]}")
                elif len(arrays) >= 1:
                    print(f"    Only array: {arrays[0]}")
        
        # Test Supabase connection
        if not test_supabase_connection():
            print("❌ Supabase connection failed - stopping test")
            return
        
        # Ask if user wants to actually write to Supabase
        write_test = input("\nDo you want to actually write this test data to Supabase? (y/N): ")
        if write_test.lower() == 'y':
            print("\nWriting test data to Supabase...")
            
            # Write test file
            test_file_id = write_test_file(test_file_data)
            if test_file_id:
                # Write test info
                test_info_data = transform_mongo_to_supabase_test_info(doc)
                test_info_data['test_file_id'] = test_file_id
                
                if write_test_info(test_info_data):
                    print(f"✅ Test successful! Created records with test_file_id: {test_file_id}")
                else:
                    print("❌ Failed to write test_info")
            else:
                print("❌ Failed to write test_file")
        else:
            print("Test transformation completed (no data written to Supabase)")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
    finally:
        if client:
            client.close()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        if sys.argv[1] == "test":
            test_single_document()
        elif sys.argv[1] == "migrate":
            # Check if a specific test name was provided
            test_name = sys.argv[2] if len(sys.argv) > 2 else None
            migrate_specific_test(test_name)
        elif sys.argv[1] == "selective":
            migrate_specific_test()
        else:
            print("Usage:")
            print("  python main.py                    # Full interactive mode")
            print("  python main.py test               # Test single document transformation")
            print("  python main.py selective          # Interactive selective migration")
            print("  python main.py migrate <testname> # Migrate specific test by name")
    else:
        main()