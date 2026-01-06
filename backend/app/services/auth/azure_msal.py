"""
Azure MSAL Authentication for OneDrive Access
Handles OAuth flow for accessing student assignments from OneDrive
"""

import msal
import httpx
from typing import List, Dict, Optional
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class AzureMSALClient:
    """Client for Azure MSAL authentication and OneDrive access"""
    
    def __init__(self):
        self.client_id = settings.azure_client_id
        self.client_secret = settings.azure_client_secret

        # IMPORTANT:
        # Using consumers to support personal Microsoft accounts
        self.authority = "https://login.microsoftonline.com/consumers"

        # MUST match Azure Portal redirect URI EXACTLY
        self.redirect_uri = settings.azure_redirect_uri
        
        self.graph_endpoint = "https://graph.microsoft.com/v1.0"
        
        self.scopes = [
            "Files.Read.All",
            "User.Read"
        ]
        
        self.msal_app = msal.ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=self.authority
        )
        
        self.access_token: Optional[str] = None

    def get_auth_url(self) -> str:
        """Generate authorization URL for OAuth flow"""
        auth_url = self.msal_app.get_authorization_request_url(
            scopes=self.scopes,
            redirect_uri=self.redirect_uri,
            response_mode="query"   # CRITICAL FIX
        )
        return auth_url
    
    async def acquire_token_by_code(self, auth_code: str) -> Dict:
        """Exchange authorization code for access token"""
        try:
            result = self.msal_app.acquire_token_by_authorization_code(
                code=auth_code,
                scopes=self.scopes,
                redirect_uri=self.redirect_uri
            )
            
            if "access_token" in result:
                self.access_token = result["access_token"]
                logger.info("Successfully acquired access token")
                return {"status": "success", "token": self.access_token}
            else:
                error = result.get("error_description", "Unknown error")
                logger.error(f"Token acquisition failed: {error}")
                return {"status": "error", "message": error}
        
        except Exception as e:
            logger.error(f"Token acquisition exception: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    async def refresh_token(self) -> bool:
        """Refresh access token using cached account"""
        try:
            accounts = self.msal_app.get_accounts()
            if accounts:
                result = self.msal_app.acquire_token_silent(
                    scopes=self.scopes,
                    account=accounts[0]
                )
                if result and "access_token" in result:
                    self.access_token = result["access_token"]
                    return True
            return False
        except Exception as e:
            logger.error(f"Token refresh failed: {str(e)}")
            return False
    
    async def list_files_in_folder(self, folder_path: str = "/assignments") -> List[Dict]:
        """List files in OneDrive folder"""
        if not self.access_token:
            raise ValueError("Not authenticated. Call acquire_token_by_code first.")
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        folder_path = folder_path.strip("/")
        
        if not folder_path or folder_path == "root":
            endpoint = f"{self.graph_endpoint}/me/drive/root/children"
        else:
            endpoint = f"{self.graph_endpoint}/me/drive/root:/{folder_path}:/children"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(endpoint, headers=headers, timeout=30.0)
            response.raise_for_status()
            
            data = response.json()
            files = []
            
            for item in data.get("value", []):
                if "file" in item:
                    files.append({
                        "id": item["id"],
                        "name": item["name"],
                        "size": item["size"],
                        "download_url": item["@microsoft.graph.downloadUrl"],
                        "mime_type": item.get("file", {}).get("mimeType", "")
                    })
            
            return files
    
    async def download_file(self, download_url: str) -> bytes:
        """Download file bytes"""
        async with httpx.AsyncClient() as client:
            response = await client.get(download_url, timeout=60.0)
            response.raise_for_status()
            return response.content
    
    async def get_student_assignments(self, folder_path: str = "/assignments") -> List[Dict]:
        files = await self.list_files_in_folder(folder_path)
        assignments = []
        
        for file_info in files:
            try:
                metadata = self._parse_filename(file_info["name"])
                content = await self.download_file(file_info["download_url"])
                
                assignments.append({
                    "metadata": metadata,
                    "content": content,
                    "file_info": file_info
                })
            except Exception:
                continue
        
        return assignments
    
    def _parse_filename(self, filename: str) -> Dict:
        name_part = filename.rsplit(".", 1)[0]
        extension = filename.rsplit(".", 1)[1].lower()
        parts = name_part.split("_")
        
        if len(parts) < 2:
            raise ValueError("Filename must follow format: studentName_rollno.ext")
        
        return {
            "student_name": parts[0],
            "roll_no": parts[1],
            "filename": filename,
            "file_type": extension
        }


# Global instance (UNCHANGED)
azure_client = AzureMSALClient()
