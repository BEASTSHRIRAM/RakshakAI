from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import re
import string
from urllib.parse import urlparse
import requests
import whois
import tldextract
from datetime import datetime
from dateutil.relativedelta import relativedelta
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/phishing", tags=["phishing"])


class URLScanRequest(BaseModel):
    url: str


class URLScanResponse(BaseModel):
    url: str
    is_phishing: bool
    risk_level: str
    features: dict


# 2. Checks for IP address in URL (Have_IP)
def havingIP(url):
    try:
        index = url.find("://")
        split_url = url[index + 3 :]
        index = split_url.find("/")
        split_url = split_url[:index]
        split_url = split_url.replace(".", "")
        counter_hex = 0
        for i in split_url:
            if i in string.hexdigits:
                counter_hex += 1
        total_len = len(split_url)
        having_IP_Address = 0
        if counter_hex >= total_len:
            having_IP_Address = 1
        return having_IP_Address
    except:
        return 0


# 3. Checks the presence of @ in URL (Have_At)
sc = ["@", "~", "`", "!", "$", "%", "&"]


def haveAtSign(url):
    flag = 0
    for i in range(len(sc)):
        if sc[i] in url:
            at = 1
            flag = 1
            break
    if flag == 0:
        at = 0
    return at


# 4. Finding the length of URL and categorizing (URL_Length)
def getLength(url):
    if len(url) < 54:
        length = 0
    else:
        length = 1
    return length


# 5. Gives number of '/' in URL (URL_Depth)
def getDepth(url):
    try:
        s = urlparse(url).path.split("/")
        depth = 0
        for j in range(len(s)):
            if len(s[j]) != 0:
                depth = depth + 1
        return depth
    except:
        return 0


# 6. Checking for redirection '//' in the url (Redirection)
def redirection(url):
    try:
        pos = url.rfind("//")
        if pos > 6:
            if pos > 7:
                return 1
            else:
                return 0
        else:
            return 0
    except:
        return 0


# 7. Existence of "HTTPS" Token in the Domain Part of the URL (https_Domain)
def httpDomain(url):
    try:
        domain = urlparse(url).netloc
        if "https" in domain:
            return 1
        else:
            return 0
    except:
        return 0


# Listing shortening services
shortening_services = (
    r"bit\.ly|goo\.gl|shorte\.st|go2l\.ink|x\.co|ow\.ly|t\.co|tinyurl|tr\.im|is\.gd|cli\.gs|"
    r"yfrog\.com|migre\.me|ff\.im|tiny\.cc|url4\.eu|twit\.ac|su\.pr|twurl\.nl|snipurl\.com|"
    r"short\.to|BudURL\.com|ping\.fm|post\.ly|Just\.as|bkite\.com|snipr\.com|fic\.kr|loopt\.us|"
    r"doiop\.com|short\.ie|kl\.am|wp\.me|rubyurl\.com|om\.ly|to\.ly|bit\.do|t\.co|lnkd\.in|db\.tt|"
    r"qr\.ae|adf\.ly|goo\.gl|bitly\.com|cur\.lv|tinyurl\.com|ow\.ly|bit\.ly|ity\.im|q\.gs|is\.gd|"
    r"po\.st|bc\.vc|twitthis\.com|u\.to|j\.mp|buzurl\.com|cutt\.us|u\.bb|yourls\.org|x\.co|"
    r"prettylinkpro\.com|scrnch\.me|filoops\.info|vzturl\.com|qr\.net|1url\.com|tweez\.me|v\.gd|"
    r"tr\.im|link\.zip\.net"
)


# 8. Checking for Shortening Services in URL (Tiny_URL)
def tinyURL(url):
    try:
        match = re.search(shortening_services, url)
        if match:
            return 1
        else:
            return 0
    except:
        return 0


# 9. Checking for Prefix or Suffix Separated by (-) in the Domain (Prefix/Suffix)
def prefixSuffix(url):
    try:
        if "-" in urlparse(url).netloc:
            return 1  # phishing
        else:
            return 0  # legitimate
    except:
        return 0


# 12. Web traffic (Web_Traffic)
def web_traffic(url):
    try:
        extract_res = tldextract.extract(url)
        url_ref = extract_res.domain + "." + extract_res.suffix
        response = requests.get(
            "https://www.alexa.com/siteinfo/" + url_ref, timeout=5
        )
        soup = BeautifulSoup(response.text, "lxml")
        rank_div = soup.find("div", {"class": "rankmini-rank"})
        if rank_div is None:
            return 1
        value = str(rank_div)[42:].split("\n")[0].replace(",", "")
        if not value.isdigit():
            return 1
        value = int(value)
        if value < 100000:
            return 0
        else:
            return 1
    except:
        return 1


# 13. Survival time of domain (Domain_Age)
def domainAge(url):
    try:
        extract_res = tldextract.extract(url)
        url_ref = extract_res.domain + "." + extract_res.suffix
        whois_res = whois.whois(url_ref)
        creation_date = whois_res.creation_date
        if isinstance(creation_date, list):
            creation_date = creation_date[0]
        if creation_date and datetime.now() > creation_date + relativedelta(months=+6):
            return 0
        else:
            return 1
    except:
        return 1


# 14. End time of domain (Domain_End)
def domainEnd(url):
    try:
        extract_res = tldextract.extract(url)
        url_ref = extract_res.domain + "." + extract_res.suffix
        domain_name = whois.whois(url_ref)
        expiration_date = domain_name.expiration_date
        if isinstance(expiration_date, str):
            try:
                expiration_date = datetime.strptime(expiration_date, "%Y-%m-%d")
            except:
                return 1
        if expiration_date is None:
            return 1
        elif isinstance(expiration_date, list):
            today = datetime.now()
            domainDate = abs((expiration_date[0] - today).days)
            if (domainDate / 30) < 6:
                return 1
            else:
                return 0
        else:
            today = datetime.now()
            domainDate = abs((expiration_date - today).days)
            if (domainDate / 30) < 6:
                return 1
            else:
                return 0
    except:
        return 1


# 15. IFrame Redirection (iFrame)
def iframe(response):
    if response == "":
        return 1
    else:
        try:
            if re.findall(r"[<iframe>|<frameBorder>]", response.text):
                return 0
            else:
                return 1
        except:
            return 1


# 16. Checks the effect of mouse over on status bar (Mouse_Over)
def mouseOver(response):
    if response == "":
        return 1
    else:
        try:
            if re.findall("<script>.+onmouseover.+</script>", response.text):
                return 1
            else:
                return 0
        except:
            return 0


# 18. Checks the number of forwardings (Web_Forwards)
def forwarding(response):
    if response == "":
        return 1
    else:
        try:
            if len(response.history) <= 2:
                return 0
            else:
                return 1
        except:
            return 1


def featureExtraction(url):
    features = []
    # Address bar based features
    features.append(havingIP(url))
    features.append(haveAtSign(url))
    features.append(getLength(url))
    features.append(getDepth(url))
    features.append(redirection(url))
    features.append(httpDomain(url))
    features.append(tinyURL(url))
    features.append(prefixSuffix(url))

    # Domain based features
    dns = 0
    try:
        extract_res = tldextract.extract(url)
        url_ref = extract_res.domain + "." + extract_res.suffix
        domain_name = whois.whois(url_ref)
    except:
        dns = 1
        domain_name = None

    features.append(dns)
    features.append(web_traffic(url))
    features.append(1 if dns == 1 else domainAge(url))
    features.append(1 if dns == 1 else domainEnd(url))

    # HTML & Javascript based features
    try:
        response = requests.get(url, timeout=5)
    except:
        response = ""

    features.append(iframe(response))
    features.append(mouseOver(response))
    features.append(forwarding(response))

    return features


@router.post("/scan", response_model=URLScanResponse)
async def scan_url(request: URLScanRequest):
    """
    Scan a URL for phishing indicators.
    Returns risk assessment based on URL features.
    """
    try:
        url = request.url
        
        # Validate URL format
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        
        # Extract features
        features = featureExtraction(url)
        
        # Count suspicious features (simplified scoring)
        suspicious_count = sum(features)
        risk_level = "low"
        is_phishing = False
        
        if suspicious_count >= 12:
            risk_level = "critical"
            is_phishing = True
        elif suspicious_count >= 9:
            risk_level = "high"
            is_phishing = True
        elif suspicious_count >= 6:
            risk_level = "medium"
            is_phishing = True
        
        return URLScanResponse(
            url=url,
            is_phishing=is_phishing,
            risk_level=risk_level,
            features={
                "having_ip": features[0],
                "have_at_sign": features[1],
                "url_length": features[2],
                "url_depth": features[3],
                "redirection": features[4],
                "https_domain": features[5],
                "tiny_url": features[6],
                "prefix_suffix": features[7],
                "dns_record": features[8],
                "web_traffic": features[9],
                "domain_age": features[10],
                "domain_end": features[11],
                "iframe": features[12],
                "mouse_over": features[13],
                "forwarding": features[14],
            },
        )
    except Exception as e:
        logger.error(f"Error scanning URL: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Error scanning URL: {str(e)}")
