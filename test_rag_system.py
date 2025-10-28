"""
Test script to demonstrate the complete RAG system workflow with Llama 3
Run this after starting the FastAPI server

Requirements:
1. Install dependencies: pip install -r requirements.txt
2. Set HUGGINGFACE_API_KEY in .env file
3. Start server: python -m uvicorn app.main:app --reload
4. Run this script: python test_rag_system.py
"""

import requests
import json
import time


class RAGSystemTester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.workspace_id = "test_workspace"
    
    def test_upload_and_process(self, file_path):
        """Test 1: Upload and process a document"""
        print("\n" + "="*60)
        print("TEST 1: Upload and Process Document")
        print("="*60)
        
        url = f"{self.base_url}/upload-and-process"
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                params = {'workspace_id': self.workspace_id}
                
                print(f"Uploading file: {file_path}")
                response = requests.post(url, files=files, params=params)
                
                if response.status_code == 200:
                    result = response.json()
                    print("\n✅ SUCCESS!")
                    print(f"Document ID: {result['document_id']}")
                    print(f"Status: {result['status']}")
                    print(f"Chunks created: {result.get('chunk_count', 'N/A')}")
                    print(f"Language: {result.get('metadata', {}).get('language', 'N/A')}")
                    print(f"Message: {result['message']}")
                    return result['document_id']
                else:
                    print(f"\n❌ FAILED: {response.status_code}")
                    print(response.text)
                    return None
                    
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            return None
    
    def test_chat(self, question):
        """Test 2: Chat with RAG"""
        print("\n" + "="*60)
        print("TEST 2: Chat with RAG")
        print("="*60)
        
        url = f"{self.base_url}/chat"
        
        data = {
            "message": question,
            "workspace_id": self.workspace_id
        }
        
        print(f"Question: {question}")
        print("\nSending chat request...")
        
        try:
            response = requests.post(url, json=data)
            
            if response.status_code == 200:
                result = response.json()
                print("\n✅ SUCCESS!")
                print("\n" + "-"*60)
                print("AI RESPONSE:")
                print("-"*60)
                print(result['response'])
                print("\n" + "-"*60)
                print(f"SOURCES: {len(result['sources'])} chunks retrieved")
                print("-"*60)
                
                for i, source in enumerate(result['sources'][:3], 1):  # Show top 3
                    print(f"\nSource {i} (score: {source['score']:.3f}):")
                    print(f"  {source['content'][:150]}...")
                
                print(f"\nConversation ID: {result['conversation_id']}")
                return result['conversation_id']
            else:
                print(f"\n❌ FAILED: {response.status_code}")
                print(response.text)
                return None
                
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            return None
    
    def test_multi_turn_conversation(self, conversation_id):
        """Test 3: Multi-turn conversation"""
        print("\n" + "="*60)
        print("TEST 3: Multi-turn Conversation")
        print("="*60)
        
        questions = [
            "Can you elaborate on that?",
            "What are the key takeaways?"
        ]
        
        url = f"{self.base_url}/chat"
        
        for i, question in enumerate(questions, 1):
            print(f"\nQuestion {i}: {question}")
            
            data = {
                "message": question,
                "workspace_id": self.workspace_id,
                "conversation_id": conversation_id
            }
            
            try:
                response = requests.post(url, json=data)
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"Response: {result['response'][:200]}...")
                else:
                    print(f"Failed: {response.status_code}")
                    
            except Exception as e:
                print(f"Error: {str(e)}")
            
            time.sleep(1)  # Brief pause between questions
    
    def test_delete_document(self, document_id):
        """Test 4: Delete document"""
        print("\n" + "="*60)
        print("TEST 4: Delete Document")
        print("="*60)
        
        url = f"{self.base_url}/document/{document_id}"
        params = {'workspace_id': self.workspace_id}
        
        print(f"Deleting document: {document_id}")
        
        try:
            response = requests.delete(url, params=params)
            
            if response.status_code == 200:
                result = response.json()
                print("\n✅ SUCCESS!")
                print(f"Message: {result.get('message', 'Document deleted')}")
            else:
                print(f"\n❌ FAILED: {response.status_code}")
                print(response.text)
                
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
    
    def run_complete_test(self, file_path, question):
        """Run all tests in sequence"""
        print("\n" + "="*60)
        print("RAG SYSTEM COMPLETE TEST SUITE")
        print("="*60)
        print(f"File: {file_path}")
        print(f"Workspace: {self.workspace_id}")
        print(f"Base URL: {self.base_url}")
        
        # Test 1: Upload and process
        document_id = self.test_upload_and_process(file_path)
        
        if not document_id:
            print("\n❌ Test suite failed - could not upload document")
            return
        
        # Wait a moment for indexing
        time.sleep(2)
        
        # Test 2: Chat
        conversation_id = self.test_chat(question)
        
        if not conversation_id:
            print("\n⚠️ Chat test failed")
            return
        
        # Test 3: Multi-turn conversation
        self.test_multi_turn_conversation(conversation_id)
        
        # Test 4: Delete document (optional - uncomment to test)
        # self.test_delete_document(document_id)
        
        print("\n" + "="*60)
        print("TEST SUITE COMPLETED!")
        print("="*60)


def main():
    """Main test function"""
    
    # Initialize tester
    tester = RAGSystemTester()
    
    # Example 1: Test with a text file
    print("\n📝 Testing with text file...")
    
    # Create a sample text file for testing
    test_file_path = "test.txt"
    
    # Check if test file exists
    try:
        with open(test_file_path, 'r') as f:
            pass
    except FileNotFoundError:
        print(f"\n⚠️ Test file '{test_file_path}' not found!")
        print("Creating a sample test file...")
        
        sample_content = """
        Artificial Intelligence and Machine Learning
        
        Artificial Intelligence (AI) is revolutionizing how we interact with technology.
        Machine learning, a subset of AI, enables computers to learn from data without 
        explicit programming.
        
        Key concepts in AI include:
        1. Neural Networks: Inspired by the human brain
        2. Deep Learning: Multiple layers of neural networks
        3. Natural Language Processing: Understanding human language
        4. Computer Vision: Interpreting visual information
        
        Applications of AI are widespread, from healthcare to finance, autonomous vehicles
        to personal assistants. The future of AI holds immense potential for solving
        complex problems and improving human life.
        """
        
        with open(test_file_path, 'w') as f:
            f.write(sample_content)
        
        print(f"✅ Created sample file: {test_file_path}")
    
    # Run complete test suite
    question = "What is artificial intelligence and what are its key concepts?"
    tester.run_complete_test(test_file_path, question)
    
    print("\n" + "="*60)
    print("💡 TIP: You can now test with your own files!")
    print("="*60)
    print("""
    Example:
    >>> from test_rag_system import RAGSystemTester
    >>> tester = RAGSystemTester()
    >>> doc_id = tester.test_upload_and_process('your_file.pdf')
    >>> tester.test_chat('Your question here')
    """)


if __name__ == "__main__":
    # Check if server is running
    try:
        response = requests.get("http://localhost:8000/docs")
        if response.status_code == 200:
            print("\n✅ Server is running!")
            main()
        else:
            print("\n⚠️ Server returned unexpected status")
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server!")
        print("\nPlease start the server first:")
        print("  cd /Users/mohamedhedibenjdida/Desktop/balkis_project/ai__chatbot")
        print("  python -m uvicorn app.main:app --reload")
        print("\nThen run this script again.")
