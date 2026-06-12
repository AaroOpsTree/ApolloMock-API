from enum import Enum

class OfferingKey(str, Enum):
    DEVOPS_DEVSECOPS   = "DEVOPS_DEVSECOPS"
    CLOUD_ENGINEERING  = "CLOUD_ENGINEERING"
    OBSERVABILITY_SRE  = "OBSERVABILITY_SRE"
    DATA_ENGINEERING   = "DATA_ENGINEERING"
    ENTERPRISE_AI      = "ENTERPRISE_AI"
    PLATFORM_SECURITY  = "PLATFORM_SECURITY"

class EngagementType(str, Enum):
    MANAGED_SERVICES = "Managed Service"
    ONE_TIME_PROJECT = "Solution / One Time Project"
    T_AND_M          = "T&M — Time & Material"
    PRODUCT_LICENSE  = "Product"
    COMBINATION      = "Combination"

class PriorityBand(str, Enum):
    HIGH   = "HIGH"
    MEDIUM = "MEDIUM"
    LOW    = "LOW"
    WATCH  = "WATCH"
