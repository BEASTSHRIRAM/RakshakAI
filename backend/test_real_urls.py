"""
Test phishing detector with real URLs
Extracts features from URLs and runs them through the detector
"""

import sys
from pathlib import Path
from url_feature_extractor import URLFeatureExtractor
from local_phishing_detector_robust import LocalPhishingDetector, analyze_url_result
import json

def test_url_with_detector(url, detector):
    """Extract features from URL and test with detector"""
    print(f"\n{'='*70}")
    print(f"🔍 Testing URL: {url}")
    print(f"{'='*70}")
    
    # Extract features
    extractor = URLFeatureExtractor()
    features = extractor.extract_features(url)
    
    if not features:
        print("❌ Failed to extract features")
        return None
    
    print("\n📊 Extracted Features:")
    for key, value in features.items():
        print(f"   • {key}: {value}")
    
    # Run through detector
    print("\n🔬 Running through detector...")
    result = detector.predict_url(features)
    
    print("\n📋 Detection Result:")
    print(json.dumps(result, indent=2))
    
    return result

def main():
    print("\n" + "="*70)
    print("🔐 PHISHING DETECTOR - REAL URL TESTING")
    print("="*70)
    
    # Initialize detector
    print("\n🚀 Initializing detector...")
    detector = LocalPhishingDetector()
    
    # Test URLs
    test_cases = [
        # Legitimate URLs
        ("https://www.google.com", "Legitimate - Google"),
        ("https://www.amazon.com/products", "Legitimate - Amazon"),
        ("https://github.com/login", "Legitimate - GitHub"),
        ("https://www.microsoft.com", "Legitimate - Microsoft"),
        
        # Phishing URLs (Educational - DO NOT VISIT)
        ("http://amaz0n-account-verify.com/login", "Phishing - Amazon impersonation"),
        ("https://secure-paypal-confirm.tk/account", "Phishing - PayPal impersonation"),
        ("http://192.168.1.1/apple/verify", "Phishing - IP address + Apple"),
        ("https://g00gle-security-alert.com/update", "Phishing - Google impersonation"),
        ("http://microsoft-password-reset.xyz/confirm", "Phishing - Microsoft impersonation"),
        ("https://amazon.verify-account.suspicious-domain.com/login", "Phishing - Domain impersonation"),
    ]
    
    results_summary = {
        "legitimate": [],
        "phishing": [],
        "errors": []
    }
    
    for url, description in test_cases:
        print(f"\n\n{'#'*70}")
        print(f"# {description}")
        print(f"{'#'*70}")
        
        try:
            result = test_url_with_detector(url, detector)
            
            if result:
                if result.get('is_phishing'):
                    results_summary["phishing"].append({
                        "url": url,
                        "score": result.get('phishing_score'),
                        "threat_type": result.get('threat_type')
                    })
                else:
                    results_summary["legitimate"].append({
                        "url": url,
                        "score": result.get('phishing_score')
                    })
        except Exception as e:
            print(f"❌ Error: {e}")
            results_summary["errors"].append({"url": url, "error": str(e)})
    
    # Print summary
    print(f"\n\n{'='*70}")
    print("📊 TEST SUMMARY")
    print(f"{'='*70}")
    
    print(f"\n✅ Legitimate URLs Detected: {len(results_summary['legitimate'])}")
    for item in results_summary['legitimate']:
        print(f"   • {item['url']}")
        print(f"     Score: {item['score']}/100")
    
    print(f"\n⚠️  Phishing URLs Detected: {len(results_summary['phishing'])}")
    for item in results_summary['phishing']:
        print(f"   • {item['url']}")
        print(f"     Score: {item['score']}/100")
        print(f"     Type: {item['threat_type']}")
    
    if results_summary['errors']:
        print(f"\n❌ Errors: {len(results_summary['errors'])}")
        for item in results_summary['errors']:
            print(f"   • {item['url']}: {item['error']}")
    
    print(f"\n{'='*70}")
    print("✅ Testing Complete!")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    main()
