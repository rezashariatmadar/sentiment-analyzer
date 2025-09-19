#!/usr/bin/env python
"""
Comprehensive test runner for Django Sentiment Analysis Application

This script runs all test categories and provides detailed reporting.
"""

import os
import sys
import django
from django.conf import settings
from django.test.utils import get_runner
from django.core.management import execute_from_command_line
import time


def setup_django():
    """Setup Django environment for testing"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sentiment_analyzer.settings')
    django.setup()


def run_test_category(test_pattern, category_name):
    """Run a specific category of tests"""
    print(f"\n{'='*60}")
    print(f"Running {category_name}")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    try:
        # Run the tests
        execute_from_command_line([
            'manage.py', 'test', test_pattern, '--verbosity=2', '--keepdb'
        ])
        
        end_time = time.time()
        duration = end_time - start_time
        print(f"\n✅ {category_name} completed in {duration:.2f} seconds")
        return True
        
    except SystemExit as e:
        end_time = time.time()
        duration = end_time - start_time
        if e.code == 0:
            print(f"\n✅ {category_name} completed in {duration:.2f} seconds")
            return True
        else:
            print(f"\n❌ {category_name} failed after {duration:.2f} seconds")
            return False
    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        print(f"\n❌ {category_name} failed with error: {e} (after {duration:.2f} seconds)")
        return False


def main():
    """Main test runner function"""
    setup_django()
    
    print("🚀 Starting Comprehensive Django Sentiment Analysis Tests")
    print("=" * 80)
    
    # Test categories to run
    test_categories = [
        ("sentiment.tests.test_services", "🔧 Unit Tests - Gemini API Service Integration"),
        ("sentiment.tests.test_models", "🗄️  Unit Tests - Django Models & Database"),
        ("sentiment.tests.test_forms", "📝 Unit Tests - Django Forms & Validation"),
        ("sentiment.tests.test_views", "🌐 Integration Tests - Django Views & API"),
        ("sentiment.tests.test_performance", "⚡ Performance & Load Tests"),
    ]
    
    results = {}
    total_start_time = time.time()
    
    # Run each test category
    for test_pattern, category_name in test_categories:
        success = run_test_category(test_pattern, category_name)
        results[category_name] = success
    
    total_end_time = time.time()
    total_duration = total_end_time - total_start_time
    
    # Print summary
    print(f"\n{'='*80}")
    print("📊 TEST SUMMARY REPORT")
    print(f"{'='*80}")
    
    passed = sum(1 for success in results.values() if success)
    failed = len(results) - passed
    
    for category, success in results.items():
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {category}")
    
    print(f"\n📈 Overall Results:")
    print(f"   • Total Categories: {len(results)}")
    print(f"   • Passed: {passed}")
    print(f"   • Failed: {failed}")
    print(f"   • Success Rate: {(passed/len(results)*100):.1f}%")
    print(f"   • Total Duration: {total_duration:.2f} seconds")
    
    if failed == 0:
        print(f"\n🎉 ALL TESTS PASSED! Your sentiment analysis application is working perfectly!")
        return 0
    else:
        print(f"\n⚠️  {failed} test categories failed. Please review the output above.")
        return 1


if __name__ == '__main__':
    # Additional test commands for specific scenarios
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'unit':
            # Run only unit tests
            setup_django()
            print("🔧 Running Unit Tests Only")
            categories = [
                ("sentiment.tests.test_services", "API Service Tests"),
                ("sentiment.tests.test_models", "Model Tests"),
                ("sentiment.tests.test_forms", "Form Tests"),
            ]
            
            for test_pattern, name in categories:
                run_test_category(test_pattern, name)
                
        elif command == 'integration':
            # Run only integration tests
            setup_django()
            print("🌐 Running Integration Tests Only")
            run_test_category("sentiment.tests.test_views", "View & API Integration Tests")
            
        elif command == 'performance':
            # Run only performance tests
            setup_django()
            print("⚡ Running Performance Tests Only")
            run_test_category("sentiment.tests.test_performance", "Performance & Load Tests")
            
        elif command == 'security':
            # Run security-focused tests
            setup_django()
            print("🔒 Running Security Tests")
            execute_from_command_line([
                'manage.py', 'test', 'sentiment.tests.test_views.SecurityTests', 
                '--verbosity=2', '--keepdb'
            ])
            
        elif command == 'coverage':
            # Run tests with coverage report
            setup_django()
            print("📊 Running Tests with Coverage Report")
            try:
                import coverage
                cov = coverage.Coverage()
                cov.start()
                
                # Run all tests
                execute_from_command_line([
                    'manage.py', 'test', 'sentiment.tests', '--verbosity=1', '--keepdb'
                ])
                
                cov.stop()
                cov.save()
                
                print("\n📈 Coverage Report:")
                cov.report()
                
                # Generate HTML coverage report
                cov.html_report(directory='htmlcov')
                print("📄 HTML coverage report generated in 'htmlcov' directory")
                
            except ImportError:
                print("❌ Coverage.py not installed. Install with: pip install coverage")
                print("🔄 Running tests without coverage...")
                execute_from_command_line([
                    'manage.py', 'test', 'sentiment.tests', '--verbosity=2', '--keepdb'
                ])
                
        elif command == 'help':
            print("🆘 Django Sentiment Analysis Test Runner")
            print("=" * 50)
            print("Usage: python run_tests.py [command]")
            print("\nAvailable commands:")
            print("  (no args)    - Run all test categories")
            print("  unit         - Run only unit tests")
            print("  integration  - Run only integration tests")
            print("  performance  - Run only performance tests")
            print("  security     - Run only security tests")
            print("  coverage     - Run tests with coverage report")
            print("  help         - Show this help message")
            print("\nExamples:")
            print("  python run_tests.py")
            print("  python run_tests.py unit")
            print("  python run_tests.py coverage")
            
        else:
            print(f"❌ Unknown command: {command}")
            print("💡 Use 'python run_tests.py help' for available commands")
            sys.exit(1)
    else:
        # Run all tests
        sys.exit(main()) 