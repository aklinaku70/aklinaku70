#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Smart Deutsch German Learning Platform
Tests LLM integration, call agent training scenarios, user management, and German language features
"""

import asyncio
import aiohttp
import json
import os
from datetime import datetime
import sys

# Get backend URL from frontend .env file
BACKEND_URL = "https://smart-deutsch.preview.emergentagent.com/api"

class SmartDeutschTester:
    def __init__(self):
        self.session = None
        self.test_results = []
        self.created_users = []
        self.created_sessions = []
        
    async def setup(self):
        """Setup test session"""
        self.session = aiohttp.ClientSession()
        
    async def cleanup(self):
        """Cleanup test session"""
        if self.session:
            await self.session.close()
            
    def log_result(self, test_name, success, details=""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        result = f"{status} - {test_name}"
        if details:
            result += f": {details}"
        print(result)
        self.test_results.append({
            'test': test_name,
            'success': success,
            'details': details
        })
        
    async def test_user_management(self):
        """Test user creation and management"""
        print("\n=== Testing User Management ===")
        
        # Test 1: Create user with German name
        try:
            user_data = {
                "name": "Müller Schmidt",
                "level": "beginner"
            }
            
            async with self.session.post(f"{BACKEND_URL}/users", json=user_data) as resp:
                if resp.status == 200:
                    user = await resp.json()
                    self.created_users.append(user['id'])
                    self.log_result("Create German User", True, f"Created user {user['name']} with ID {user['id']}")
                    
                    # Test 2: Get specific user
                    async with self.session.get(f"{BACKEND_URL}/users/{user['id']}") as get_resp:
                        if get_resp.status == 200:
                            retrieved_user = await get_resp.json()
                            self.log_result("Get Specific User", True, f"Retrieved user {retrieved_user['name']}")
                        else:
                            self.log_result("Get Specific User", False, f"Status: {get_resp.status}")
                else:
                    self.log_result("Create German User", False, f"Status: {resp.status}")
                    
        except Exception as e:
            self.log_result("Create German User", False, f"Exception: {str(e)}")
            
        # Test 3: Get all users
        try:
            async with self.session.get(f"{BACKEND_URL}/users") as resp:
                if resp.status == 200:
                    users = await resp.json()
                    self.log_result("Get All Users", True, f"Retrieved {len(users)} users")
                else:
                    self.log_result("Get All Users", False, f"Status: {resp.status}")
        except Exception as e:
            self.log_result("Get All Users", False, f"Exception: {str(e)}")
            
    async def test_session_management(self):
        """Test chat session creation and management"""
        print("\n=== Testing Session Management ===")
        
        if not self.created_users:
            self.log_result("Session Management", False, "No users available for testing")
            return
            
        user_id = self.created_users[0]
        
        # Test different session types and scenarios
        test_sessions = [
            {"session_type": "conversation", "scenario": None, "level": "beginner"},
            {"session_type": "call_training", "scenario": "restaurant", "level": "intermediate"},
            {"session_type": "call_training", "scenario": "job_interview", "level": "advanced"},
            {"session_type": "call_training", "scenario": "customer_service", "level": "beginner"},
            {"session_type": "call_training", "scenario": "phone_call", "level": "intermediate"}
        ]
        
        for i, session_data in enumerate(test_sessions):
            try:
                session_data["user_id"] = user_id
                
                async with self.session.post(f"{BACKEND_URL}/sessions", json=session_data) as resp:
                    if resp.status == 200:
                        session = await resp.json()
                        self.created_sessions.append(session['id'])
                        scenario_text = f" ({session_data['scenario']})" if session_data['scenario'] else ""
                        self.log_result(f"Create {session_data['session_type']} Session{scenario_text}", 
                                      True, f"Session ID: {session['id']}")
                    else:
                        self.log_result(f"Create {session_data['session_type']} Session", 
                                      False, f"Status: {resp.status}")
            except Exception as e:
                self.log_result(f"Create {session_data['session_type']} Session", 
                              False, f"Exception: {str(e)}")
                
        # Test getting user sessions
        try:
            async with self.session.get(f"{BACKEND_URL}/users/{user_id}/sessions") as resp:
                if resp.status == 200:
                    sessions = await resp.json()
                    self.log_result("Get User Sessions", True, f"Retrieved {len(sessions)} sessions")
                else:
                    self.log_result("Get User Sessions", False, f"Status: {resp.status}")
        except Exception as e:
            self.log_result("Get User Sessions", False, f"Exception: {str(e)}")
            
    async def test_scenarios_endpoint(self):
        """Test learning scenarios endpoint"""
        print("\n=== Testing Learning Scenarios ===")
        
        try:
            async with self.session.get(f"{BACKEND_URL}/scenarios") as resp:
                if resp.status == 200:
                    scenarios = await resp.json()
                    # Check if all expected scenarios are present
                    expected_scenarios = ["restaurant", "job_interview", "customer_service", "phone_call"]
                    call_scenarios = scenarios.get("call_training", {}).get("scenarios", {})
                    
                    all_present = all(scenario in call_scenarios for scenario in expected_scenarios)
                    self.log_result("Get Learning Scenarios", all_present, 
                                  f"Found scenarios: {list(call_scenarios.keys())}")
                else:
                    self.log_result("Get Learning Scenarios", False, f"Status: {resp.status}")
        except Exception as e:
            self.log_result("Get Learning Scenarios", False, f"Exception: {str(e)}")
            
    async def test_german_conversation_ai(self):
        """Test German conversation AI with different scenarios"""
        print("\n=== Testing German Conversation AI ===")
        
        if not self.created_sessions:
            self.log_result("German AI Testing", False, "No sessions available for testing")
            return
            
        user_id = self.created_users[0] if self.created_users else "test-user"
        
        # Test conversations for different scenarios with realistic German
        test_conversations = [
            {
                "session_id": self.created_sessions[0] if len(self.created_sessions) > 0 else "test",
                "message": "Hallo! Wie geht es Ihnen heute?",
                "scenario": "general conversation"
            },
            {
                "session_id": self.created_sessions[1] if len(self.created_sessions) > 1 else "test",
                "message": "Guten Tag! Ich hätte gerne einen Tisch für zwei Personen.",
                "scenario": "restaurant"
            },
            {
                "session_id": self.created_sessions[2] if len(self.created_sessions) > 2 else "test",
                "message": "Guten Tag! Ich bewerbe mich für die Stelle als Softwareentwickler.",
                "scenario": "job interview"
            },
            {
                "session_id": self.created_sessions[3] if len(self.created_sessions) > 3 else "test",
                "message": "Hallo, ich habe ein Problem mit meiner Bestellung.",
                "scenario": "customer service"
            },
            {
                "session_id": self.created_sessions[4] if len(self.created_sessions) > 4 else "test",
                "message": "Hallo, ist Herr Müller da?",
                "scenario": "phone call"
            }
        ]
        
        for conv in test_conversations:
            try:
                chat_data = {
                    "session_id": conv["session_id"],
                    "user_id": user_id,
                    "content": conv["message"]
                }
                
                async with self.session.post(f"{BACKEND_URL}/chat", json=chat_data) as resp:
                    if resp.status == 200:
                        response = await resp.json()
                        
                        # Check if response is in German
                        ai_response = response.get("response", "")
                        has_german_response = len(ai_response) > 0
                        has_feedback = "feedback" in response
                        has_suggestions = "suggestions" in response and len(response["suggestions"]) > 0
                        
                        success = has_german_response and has_feedback and has_suggestions
                        details = f"Response length: {len(ai_response)}, Feedback: {has_feedback}, Suggestions: {len(response.get('suggestions', []))}"
                        
                        self.log_result(f"German AI Chat - {conv['scenario']}", success, details)
                        
                        # Print sample response for verification
                        if has_german_response:
                            print(f"  Sample AI Response: {ai_response[:100]}...")
                            
                    else:
                        error_text = await resp.text()
                        self.log_result(f"German AI Chat - {conv['scenario']}", False, 
                                      f"Status: {resp.status}, Error: {error_text}")
                        
            except Exception as e:
                self.log_result(f"German AI Chat - {conv['scenario']}", False, f"Exception: {str(e)}")
                
    async def test_message_retrieval(self):
        """Test message retrieval for sessions"""
        print("\n=== Testing Message Retrieval ===")
        
        if not self.created_sessions:
            self.log_result("Message Retrieval", False, "No sessions available for testing")
            return
            
        # Test getting messages for the first session
        session_id = self.created_sessions[0]
        
        try:
            async with self.session.get(f"{BACKEND_URL}/sessions/{session_id}/messages") as resp:
                if resp.status == 200:
                    messages = await resp.json()
                    self.log_result("Get Session Messages", True, f"Retrieved {len(messages)} messages")
                    
                    # Check message structure
                    if messages:
                        msg = messages[0]
                        has_required_fields = all(field in msg for field in ['id', 'content', 'is_user', 'timestamp'])
                        self.log_result("Message Structure Validation", has_required_fields, 
                                      f"Fields present: {list(msg.keys())}")
                else:
                    self.log_result("Get Session Messages", False, f"Status: {resp.status}")
        except Exception as e:
            self.log_result("Get Session Messages", False, f"Exception: {str(e)}")
            
    async def test_llm_integration(self):
        """Test LLM integration specifically"""
        print("\n=== Testing LLM Integration ===")
        
        if not self.created_sessions:
            self.log_result("LLM Integration", False, "No sessions available for testing")
            return
            
        user_id = self.created_users[0] if self.created_users else "test-user"
        session_id = self.created_sessions[0]
        
        # Test with a complex German sentence to verify LLM processing
        complex_german = "Entschuldigung, könnten Sie mir bitte erklären, wie ich zum Hauptbahnhof komme? Ich bin neu in der Stadt."
        
        try:
            chat_data = {
                "session_id": session_id,
                "user_id": user_id,
                "content": complex_german
            }
            
            async with self.session.post(f"{BACKEND_URL}/chat", json=chat_data) as resp:
                if resp.status == 200:
                    response = await resp.json()
                    
                    # Verify LLM integration components
                    ai_response = response.get("response", "")
                    feedback = response.get("feedback", {})
                    suggestions = response.get("suggestions", [])
                    
                    # Check if response seems AI-generated (length and content)
                    is_substantial = len(ai_response) > 20
                    has_analysis = isinstance(feedback, dict) and len(feedback) > 0
                    has_learning_suggestions = len(suggestions) > 0
                    
                    success = is_substantial and has_analysis and has_learning_suggestions
                    
                    self.log_result("LLM Integration Test", success, 
                                  f"Response: {len(ai_response)} chars, Feedback keys: {list(feedback.keys())}, Suggestions: {len(suggestions)}")
                    
                    if success:
                        print(f"  AI Response Sample: {ai_response[:150]}...")
                        print(f"  Feedback: {feedback}")
                        print(f"  Suggestions: {suggestions}")
                        
                else:
                    error_text = await resp.text()
                    self.log_result("LLM Integration Test", False, f"Status: {resp.status}, Error: {error_text}")
                    
        except Exception as e:
            self.log_result("LLM Integration Test", False, f"Exception: {str(e)}")
            
    async def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Smart Deutsch Backend Testing")
        print(f"Testing against: {BACKEND_URL}")
        
        await self.setup()
        
        try:
            # Run tests in logical order
            await self.test_user_management()
            await self.test_session_management()
            await self.test_scenarios_endpoint()
            await self.test_german_conversation_ai()
            await self.test_message_retrieval()
            await self.test_llm_integration()
            
        finally:
            await self.cleanup()
            
        # Print summary
        print("\n" + "="*50)
        print("🎯 TEST SUMMARY")
        print("="*50)
        
        passed = sum(1 for result in self.test_results if result['success'])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        # Show failed tests
        failed_tests = [result for result in self.test_results if not result['success']]
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['details']}")
        else:
            print("\n✅ ALL TESTS PASSED!")
            
        return passed == total

async def main():
    """Main test runner"""
    tester = SmartDeutschTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 All backend tests completed successfully!")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests failed. Check the details above.")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())