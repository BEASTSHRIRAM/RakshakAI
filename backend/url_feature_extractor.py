import re
from urllib.parse import urlparse
import json

class URLFeatureExtractor:
    """Extract features from URLs for phishing detection"""
    
    @staticmethod
    def extract_features(url):
        """Extract all features from a URL"""
        try:
            parsed = urlparse(url)
            
            features = {
                'NumDots': url.count('.'),
                'SubdomainLevel': URLFeatureExtractor._get_subdomain_level(parsed.netloc),
                'PathLevel': URLFeatureExtractor._get_path_level(parsed.path),
                'UrlLength': len(url),
                'NumDash': url.count('-'),
                'NumDashInHostname': parsed.netloc.count('-'),
                'AtSymbol': 1 if '@' in url else 0,
                'TildeSymbol': 1 if '~' in url else 0,
                'NumUnderscore': url.count('_'),
                'NumPercent': url.count('%'),
                'NumQueryComponents': len(parsed.query.split('&')) if parsed.query else 0,
                'NumAmpersand': parsed.query.count('&') if parsed.query else 0,
                'NumHash': url.count('#'),
                'NumNumericChars': sum(1 for c in url if c.isdigit()),
                'NoHttps': 0 if parsed.scheme == 'https' else 1,
                'RandomString': URLFeatureExtractor._has_random_string(parsed.netloc),
                'IpAddress': URLFeatureExtractor._has_ip_address(parsed.netloc),
                'DomainInSubdomains': URLFeatureExtractor._domain_in_subdomains(parsed.netloc),
                'DomainInPaths': URLFeatureExtractor._domain_in_paths(parsed.path),
                'HttpsInHostname': 1 if 'https' in parsed.netloc.lower() else 0,
                'HostnameLength': len(parsed.netloc),
                'PathLength': len(parsed.path),
                'QueryLength': len(parsed.query),
                'DoubleSlashInPath': 1 if '//' in parsed.path else 0,
                'NumSensitiveWords': URLFeatureExtractor._count_sensitive_words(url),
                'EmbeddedBrandName': URLFeatureExtractor._has_embedded_brand(url),
                'PctExtHyperlinks': 0,  # Would need HTML parsing
                'PctExtResourceUrls': 0  # Would need HTML parsing
            }
            
            return features
        except Exception as e:
            print(f"Error extracting features: {e}")
            return None
    
    @staticmethod
    def _get_subdomain_level(netloc):
        """Count subdomain levels"""
        return netloc.count('.') - 1 if '.' in netloc else 0
    
    @staticmethod
    def _get_path_level(path):
        """Count path depth"""
        if not path or path == '/':
            return 0
        return path.count('/') - 1
    
    @staticmethod
    def _has_random_string(netloc):
        """Check for random character sequences"""
        # Look for sequences of random characters (not common words)
        random_patterns = [
            r'[a-z0-9]{10,}',  # Long random strings
            r'[0-9]{5,}',      # Long number sequences
        ]
        for pattern in random_patterns:
            if re.search(pattern, netloc, re.IGNORECASE):
                return 1
        return 0
    
    @staticmethod
    def _has_ip_address(netloc):
        """Check if URL uses IP address"""
        ip_pattern = r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'
        return 1 if re.search(ip_pattern, netloc) else 0
    
    @staticmethod
    def _domain_in_subdomains(netloc):
        """Check if domain name appears in subdomains"""
        parts = netloc.split('.')
        if len(parts) > 2:
            # Check if any subdomain contains common domain names
            common_domains = ['amazon', 'apple', 'google', 'microsoft', 'facebook', 'paypal', 'bank']
            for part in parts[:-2]:  # Check all but last two parts
                if any(domain in part.lower() for domain in common_domains):
                    return 1
        return 0
    
    @staticmethod
    def _domain_in_paths(path):
        """Check if domain name appears in path"""
        common_domains = ['amazon', 'apple', 'google', 'microsoft', 'facebook', 'paypal', 'bank']
        for domain in common_domains:
            if domain in path.lower():
                return 1
        return 0
    
    @staticmethod
    def _count_sensitive_words(url):
        """Count sensitive/suspicious words"""
        sensitive_words = [
            'verify', 'confirm', 'urgent', 'act', 'click', 'update', 'validate',
            'authenticate', 'suspended', 'locked', 'unusual', 'activity', 'secure',
            'account', 'login', 'password', 'confirm', 'identity'
        ]
        count = 0
        url_lower = url.lower()
        for word in sensitive_words:
            if word in url_lower:
                count += 1
        return count
    
    @staticmethod
    def _has_embedded_brand(url):
        """Check for embedded brand names"""
        brands = ['amazon', 'apple', 'google', 'microsoft', 'facebook', 'paypal', 'bank', 'netflix', 'twitter']
        url_lower = url.lower()
        for brand in brands:
            if brand in url_lower:
                return 1
        return 0

def test_url(url):
    """Test a URL and display results"""
    print(f"\n{'='*70}")
    print(f"🔍 Analyzing URL: {url}")
    print(f"{'='*70}")
    
    extractor = URLFeatureExtractor()
    features = extractor.extract_features(url)
    
    if features:
        print("\n📊 Extracted Features:")
        print(json.dumps(features, indent=2))
        return features
    else:
        print("❌ Failed to extract features")
        return None

# Example phishing URLs to test
PHISHING_URLS = [
    # Real-world phishing examples (educational)
    "http://amaz0n-account-verify.com/login",
    "https://secure-paypal-confirm.tk/account",
    "http://192.168.1.1/apple/verify",
    "https://g00gle-security-alert.com/update",
    "http://microsoft-password-reset.xyz/confirm",
    "https://amazon.verify-account.suspicious-domain.com/login",
    "http://bit.ly/phishing-link",
]

LEGITIMATE_URLS = [
    "https://www.google.com",
    "https://www.amazon.com/products",
    "https://github.com/login",
    "https://www.microsoft.com/en-us/",
    "https://www.apple.com/support",
]

if __name__ == "__main__":
    print("\n" + "="*70)
    print("🧪 URL FEATURE EXTRACTION TEST")
    print("="*70)
    
    print("\n✅ LEGITIMATE URLs:")
    for url in LEGITIMATE_URLS:
        test_url(url)
    
    print("\n\n⚠️  PHISHING URLs (Educational):")
    for url in PHISHING_URLS:
        test_url(url)
