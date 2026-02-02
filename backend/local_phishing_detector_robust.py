# Robust local phishing detector that handles missing model files
import joblib
import pandas as pd
import numpy as np
import json
from datetime import datetime
import time
import os

class LocalPhishingDetector:
    def __init__(self, model_path=None):
        """Initialize the local phishing detector with fallback"""
        print("Loading phishing detection model...")
        self.model_loaded = False
        self.detector = None
        
        # Try to load the model if path is provided and file exists
        if model_path and os.path.exists(model_path):
            try:
                self.detector = joblib.load(model_path)
                self.model_loaded = True
                print("✅ Model loaded successfully!")
                print(f"   • Features count: {len(self.detector.feature_names)}")
                print(f"   • Model type: Ensemble (Random Forest + Logistic Regression)")
                return
            except Exception as e:
                print(f"❌ Error loading model: {e}")
        
        # If model loading fails or file doesn't exist, create fallback
        print("🔄 Creating rule-based fallback detector...")
        self._create_fallback_detector()
    
    def _create_fallback_detector(self):
        """Create a simple rule-based detector as fallback"""
        class FallbackDetector:
            def __init__(self):
                self.feature_names = [
                    'NumDots', 'SubdomainLevel', 'PathLevel', 'UrlLength', 'NumDash',
                    'NumDashInHostname', 'AtSymbol', 'TildeSymbol', 'NumUnderscore',
                    'NumPercent', 'NumQueryComponents', 'NumAmpersand', 'NumHash',
                    'NumNumericChars', 'NoHttps', 'RandomString', 'IpAddress',
                    'DomainInSubdomains', 'DomainInPaths', 'HttpsInHostname',
                    'HostnameLength', 'PathLength', 'QueryLength', 'DoubleSlashInPath',
                    'NumSensitiveWords', 'EmbeddedBrandName', 'PctExtHyperlinks',
                    'PctExtResourceUrls'
                ]
            
            def predict_single(self, features_dict):
                """Simple rule-based prediction"""
                # Calculate risk score based on suspicious features
                risk_score = 0
                suspicious_elements = []
                
                # Get the URL from features (if available)
                url_text = features_dict.get('_url_text', '').lower()
                
                # CRITICAL: Check for government/sensitive domain impersonation
                sensitive_keywords = {
                    'aadhaar': 100,  # Indian ID - CRITICAL
                    'pan': 90,       # Tax ID - CRITICAL
                    'kyc': 85,       # Know Your Customer - HIGH RISK
                    'bank': 80,      # Banking - HIGH RISK
                    'verify': 70,    # Verification - HIGH RISK
                    'confirm': 70,   # Confirmation - HIGH RISK
                    'update': 65,    # Update - MEDIUM RISK
                    'validate': 65,  # Validation - MEDIUM RISK
                }
                
                for keyword, score in sensitive_keywords.items():
                    if keyword in url_text:
                        risk_score += score
                        suspicious_elements.append({
                            "type": "sensitive_domain_keyword",
                            "description": f"Contains sensitive keyword: '{keyword}' - commonly used in phishing",
                            "severity": "high" if score >= 80 else "medium"
                        })
                
                # Check for legitimate government domains (whitelist)
                legitimate_domains = [
                    'uidai.gov.in',
                    'myaadhaar.uidai.gov.in',
                    'incometaxindiaefiling.gov.in',
                    'rbi.org.in',
                    'sbi.co.in',
                    'icicibank.com',
                    'hdfc.com'
                ]
                
                is_legitimate = any(domain in url_text for domain in legitimate_domains)
                
                # If sensitive keyword found but NOT on legitimate domain, HIGH RISK
                if any(kw in url_text for kw in sensitive_keywords.keys()) and not is_legitimate:
                    risk_score += 50  # CRITICAL boost for impersonation
                    suspicious_elements.append({
                        "type": "domain_impersonation",
                        "description": "Sensitive domain impersonation detected - NOT official government/bank domain",
                        "severity": "high"
                    })
                
                # URL length check
                url_length = features_dict.get('UrlLength', 0)
                if url_length > 100:
                    risk_score += 25
                    severity = "high" if url_length > 200 else "medium"
                    suspicious_elements.append({
                        "type": "url_length",
                        "description": f"Unusually long URL ({url_length} characters)",
                        "severity": severity
                    })
                
                # Excessive dots
                num_dots = features_dict.get('NumDots', 0)
                if num_dots > 5:
                    risk_score += 30
                    suspicious_elements.append({
                        "type": "excessive_dots",
                        "description": f"Excessive dots in URL ({num_dots} dots)",
                        "severity": "high"
                    })
                
                # Deep subdomain structure
                subdomain_level = features_dict.get('SubdomainLevel', 0)
                if subdomain_level > 3:
                    risk_score += 25
                    suspicious_elements.append({
                        "type": "deep_subdomain",
                        "description": f"Deep subdomain structure (level {subdomain_level})",
                        "severity": "high"
                    })
                
                # No HTTPS
                no_https = features_dict.get('NoHttps', 0)
                if no_https > 0:
                    risk_score += 15
                    suspicious_elements.append({
                        "type": "no_https",
                        "description": "No HTTPS encryption",
                        "severity": "medium"
                    })
                
                # IP address usage
                ip_address = features_dict.get('IpAddress', 0)
                if ip_address > 0:
                    risk_score += 35
                    suspicious_elements.append({
                        "type": "ip_address",
                        "description": "Uses IP address instead of domain name",
                        "severity": "high"
                    })
                
                # Brand impersonation
                embedded_brand = features_dict.get('EmbeddedBrandName', 0)
                if embedded_brand > 0:
                    risk_score += 40
                    suspicious_elements.append({
                        "type": "brand_impersonation",
                        "description": "Contains embedded brand names",
                        "severity": "high"
                    })
                
                # Random strings
                random_string = features_dict.get('RandomString', 0)
                if random_string > 0:
                    risk_score += 20
                    suspicious_elements.append({
                        "type": "random_string",
                        "description": "Contains random character sequences",
                        "severity": "medium"
                    })
                
                # Sensitive words
                sensitive_words = features_dict.get('NumSensitiveWords', 0)
                if sensitive_words > 0:
                    risk_score += 30
                    suspicious_elements.append({
                        "type": "sensitive_words",
                        "description": f"Contains {sensitive_words} sensitive words",
                        "severity": "high"
                    })
                
                # Determine if phishing based on risk score
                is_phishing = risk_score >= 50
                confidence = min(0.95, max(0.6, risk_score / 100))
                
                # Determine threat type
                if not is_phishing:
                    threat_type = "legitimate"
                elif embedded_brand > 0 or sensitive_words > 0:
                    threat_type = "credential_harvesting"
                elif ip_address > 0 or random_string > 0:
                    threat_type = "malware_distribution"
                elif subdomain_level > 3:
                    threat_type = "spear_phishing"
                else:
                    threat_type = "phishing"
                
                # Generate recommendation
                if risk_score < 30:
                    recommendation = "URL appears legitimate. Safe to proceed."
                elif risk_score < 50:
                    recommendation = "URL appears mostly safe but exercise caution."
                elif risk_score < 70:
                    recommendation = "URL shows suspicious characteristics. Verify source before proceeding."
                elif risk_score < 85:
                    recommendation = "High risk URL detected. Avoid clicking and report if received via email."
                else:
                    recommendation = "Extremely high risk phishing URL. Block immediately and report to security team."
                
                return {
                    "is_phishing": is_phishing,
                    "phishing_score": round(risk_score, 2),
                    "threat_type": threat_type,
                    "confidence": round(confidence, 3),
                    "suspicious_elements": suspicious_elements,
                    "recommendation": recommendation
                }
        
        self.detector = FallbackDetector()
        print("⚠️  Using rule-based fallback detector")
        print(f"   • Features count: {len(self.detector.feature_names)}")
        print(f"   • Detection method: Rule-based analysis")
    
    def predict_url(self, url_features, url_text=None):
        """Predict if a URL is phishing"""
        try:
            start_time = time.time()
            
            if not self.detector:
                return {
                    "error": "Model not loaded",
                    "is_phishing": False,
                    "phishing_score": 0.0,
                    "threat_type": "unknown",
                    "confidence": 0.0,
                    "suspicious_elements": [],
                    "recommendation": "Model not available",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Add URL text for keyword analysis
            if url_text:
                url_features['_url_text'] = url_text
            
            # Make prediction using the loaded model or fallback
            result = self.detector.predict_single(url_features)
            
            # Add inference time
            inference_time = (time.time() - start_time) * 1000
            result["inference_time_ms"] = round(inference_time, 2)
            
            return result
            
        except Exception as e:
            return {
                "error": str(e),
                "is_phishing": False,
                "phishing_score": 0.0,
                "threat_type": "error",
                "confidence": 0.0,
                "suspicious_elements": [],
                "recommendation": "Error occurred during prediction",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def predict_batch(self, url_list):
        """Predict multiple URLs"""
        results = []
        start_time = time.time()
        
        for i, url_features in enumerate(url_list):
            try:
                result = self.detector.predict_single(url_features)
                result["url_index"] = i
                results.append(result)
            except Exception as e:
                results.append({
                    "url_index": i,
                    "error": str(e),
                    "is_phishing": None,
                    "phishing_score": None
                })
        
        total_time = (time.time() - start_time) * 1000
        
        return {
            "results": results,
            "batch_size": len(url_list),
            "total_inference_time_ms": round(total_time, 2)
        }
    
    def get_required_features(self):
        """Get list of required features"""
        if self.detector and hasattr(self.detector, 'feature_names'):
            return self.detector.feature_names
        else:
            return [
                'NumDots', 'SubdomainLevel', 'PathLevel', 'UrlLength', 'NumDash',
                'NumDashInHostname', 'AtSymbol', 'TildeSymbol', 'NumUnderscore',
                'NumPercent', 'NumQueryComponents', 'NumAmpersand', 'NumHash',
                'NumNumericChars', 'NoHttps', 'RandomString', 'IpAddress',
                'DomainInSubdomains', 'DomainInPaths', 'HttpsInHostname',
                'HostnameLength', 'PathLength', 'QueryLength', 'DoubleSlashInPath',
                'NumSensitiveWords', 'EmbeddedBrandName', 'PctExtHyperlinks',
                'PctExtResourceUrls'
            ]

def create_url_features_template():
    """Create a template for URL features"""
    template = {
        'NumDots': 0,           # Number of dots in URL
        'SubdomainLevel': 0,    # Subdomain depth level
        'PathLevel': 0,         # Path depth level
        'UrlLength': 0,         # Total URL length
        'NumDash': 0,           # Number of dashes
        'NumDashInHostname': 0, # Number of dashes in hostname
        'AtSymbol': 0,          # Has @ symbol (0/1)
        'TildeSymbol': 0,       # Has ~ symbol (0/1)
        'NumUnderscore': 0,     # Number of underscores
        'NumPercent': 0,        # Number of % symbols
        'NumQueryComponents': 0, # Number of query parameters
        'NumAmpersand': 0,      # Number of & symbols
        'NumHash': 0,           # Number of # symbols
        'NumNumericChars': 0,   # Number of numeric characters
        'NoHttps': 0,           # No HTTPS (0/1)
        'RandomString': 0,      # Has random strings (0/1)
        'IpAddress': 0,         # Uses IP address (0/1)
        'DomainInSubdomains': 0, # Domain name in subdomains (0/1)
        'DomainInPaths': 0,     # Domain name in paths (0/1)
        'HttpsInHostname': 0,   # HTTPS in hostname (0/1)
        'HostnameLength': 0,    # Length of hostname
        'PathLength': 0,        # Length of path
        'QueryLength': 0,       # Length of query string
        'DoubleSlashInPath': 0, # Double slash in path (0/1)
        'NumSensitiveWords': 0, # Number of sensitive words
        'EmbeddedBrandName': 0, # Has embedded brand names (0/1)
        'PctExtHyperlinks': 0,  # Percentage of external hyperlinks
        'PctExtResourceUrls': 0 # Percentage of external resource URLs
    }
    return template

def analyze_url_result(result):
    """Analyze and display URL analysis result"""
    print(f"\n🔍 URL Analysis Result:")
    print(f"   • Phishing: {'YES' if result.get('is_phishing') else 'NO'}")
    print(f"   • Risk Score: {result.get('phishing_score', 'N/A')}/100")
    print(f"   • Threat Type: {result.get('threat_type', 'N/A')}")
    print(f"   • Confidence: {result.get('confidence', 'N/A')}")
    print(f"   • Inference Time: {result.get('inference_time_ms', 'N/A')}ms")
    
    if result.get('suspicious_elements'):
        print(f"   • Suspicious Elements:")
        for element in result['suspicious_elements']:
            severity = element['severity'].upper()
            print(f"     - [{severity}] {element['type']}: {element['description']}")
    
    print(f"   • Recommendation: {result.get('recommendation', 'N/A')}")

# Example usage and testing
def main():
    print("="*60)
    print("🔍 LOCAL PHISHING DETECTION MODEL")
    print("="*60)
    
    # Initialize the detector (will try to load model, fallback if not found)
    model_path = "phishing_detector_model.pkl"  # Update this path if needed
    detector = LocalPhishingDetector(model_path)
    
    print(f"\n📋 Required Features ({len(detector.get_required_features())}):") 
    for i, feature in enumerate(detector.get_required_features(), 1):
        print(f"   {i:2d}. {feature}")
    
    # Example 1: Test with a legitimate URL
    print(f"\n" + "="*60)
    print("🧪 TESTING WITH SAMPLE URLs")
    print("="*60)
    
    print("\n1️⃣ Testing Legitimate URL:")
    legitimate_url = {
        'NumDots': 2, 'SubdomainLevel': 0, 'PathLevel': 1, 'UrlLength': 25,
        'NumDash': 0, 'NumDashInHostname': 0, 'AtSymbol': 0, 'TildeSymbol': 0,
        'NumUnderscore': 0, 'NumPercent': 0, 'NumQueryComponents': 0,
        'NumAmpersand': 0, 'NumHash': 0, 'NumNumericChars': 0, 'NoHttps': 0,
        'RandomString': 0, 'IpAddress': 0, 'DomainInSubdomains': 0,
        'DomainInPaths': 0, 'HttpsInHostname': 0, 'HostnameLength': 15,
        'PathLength': 8, 'QueryLength': 0, 'DoubleSlashInPath': 0,
        'NumSensitiveWords': 0, 'EmbeddedBrandName': 0, 'PctExtHyperlinks': 0,
        'PctExtResourceUrls': 0
    }
    
    result1 = detector.predict_url(legitimate_url)
    print(json.dumps(result1, indent=2))
    
    # Example 2: Test with a suspicious URL
    print("\n2️⃣ Testing Suspicious URL:")
    suspicious_url = {
        'NumDots': 8, 'SubdomainLevel': 4, 'PathLevel': 6, 'UrlLength': 150,
        'NumDash': 5, 'NumDashInHostname': 2, 'AtSymbol': 1, 'TildeSymbol': 0,
        'NumUnderscore': 3, 'NumPercent': 2, 'NumQueryComponents': 5,
        'NumAmpersand': 3, 'NumHash': 1, 'NumNumericChars': 15, 'NoHttps': 1,
        'RandomString': 1, 'IpAddress': 0, 'DomainInSubdomains': 1,
        'DomainInPaths': 1, 'HttpsInHostname': 0, 'HostnameLength': 45,
        'PathLength': 80, 'QueryLength': 25, 'DoubleSlashInPath': 1,
        'NumSensitiveWords': 2, 'EmbeddedBrandName': 1, 'PctExtHyperlinks': 0.8,
        'PctExtResourceUrls': 0.6
    }
    
    result2 = detector.predict_url(suspicious_url)
    print(json.dumps(result2, indent=2))
    
    # Example 3: Batch prediction
    print("\n3️⃣ Testing Batch Prediction:")
    batch_results = detector.predict_batch([legitimate_url, suspicious_url])
    print(f"Batch processed {batch_results['batch_size']} URLs in {batch_results['total_inference_time_ms']:.2f}ms")
    
    for result in batch_results['results']:
        url_idx = result['url_index']
        is_phishing = result.get('is_phishing', 'Error')
        score = result.get('phishing_score', 'N/A')
        print(f"   URL {url_idx}: Phishing={is_phishing}, Score={score}")
    
    print(f"\n✅ Detector Status:")
    print(f"   • Model loaded: {detector.model_loaded}")
    print(f"   • Detection method: {'ML Model' if detector.model_loaded else 'Rule-based'}")
    print(f"   • Required features: {len(detector.get_required_features())}")

if __name__ == "__main__":
    main()

print("\n" + "="*60)
print("📖 USAGE INSTRUCTIONS")
print("="*60)
print("1. This detector works with or without the model file")
print("2. If model file is missing, it uses rule-based detection")
print("3. For custom usage, import and use the classes/functions")
print("4. Place 'phishing_detector_model.pkl' in the same directory for ML model")
print("="*60)
