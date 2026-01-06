"""
Google Drive API Client
Handles fetching teacher reference materials from Google Drive
"""

from google.oauth2.credentials import Credentials
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from typing import List, Dict
import io
import logging
from app.config import settings

logger = logging.getLogger(__name__)


class GoogleDriveClient:
    """Client for Google Drive API access"""
    
    def __init__(self):
        self.credentials_path = settings.google_drive_credentials
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Google Drive service with credentials"""
        try:
            # Use service account credentials
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/drive.readonly']
            )
            
            self.service = build('drive', 'v3', credentials=credentials)
            logger.info("Google Drive service initialized successfully")
        
        except Exception as e:
            logger.error(f"Failed to initialize Google Drive service: {str(e)}")
            raise
    
    async def list_files_in_folder(self, folder_id: str) -> List[Dict]:
        """
        List all files in a Google Drive folder
        
        Args:
            folder_id: Google Drive folder ID
        
        Returns:
            List of file metadata dicts
        """
        try:
            query = f"'{folder_id}' in parents and trashed=false"
            
            results = self.service.files().list(
                q=query,
                fields="files(id, name, mimeType, size)",
                pageSize=100
            ).execute()
            
            files = results.get('files', [])
            
            # Filter for supported file types
            supported_types = [
                'application/pdf',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/vnd.openxmlformats-officedocument.presentationml.presentation'
            ]
            
            filtered_files = [
                f for f in files 
                if f.get('mimeType') in supported_types
            ]
            
            logger.info(f"Found {len(filtered_files)} reference files in Google Drive")
            return filtered_files
        
        except Exception as e:
            logger.error(f"Error listing Google Drive files: {str(e)}")
            raise
    
    async def download_file(self, file_id: str) -> bytes:
        """
        Download file content from Google Drive
        
        Args:
            file_id: Google Drive file ID
        
        Returns:
            File content as bytes
        """
        try:
            request = self.service.files().get_media(fileId=file_id)
            file_buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(file_buffer, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    logger.debug(f"Download progress: {int(status.progress() * 100)}%")
            
            file_buffer.seek(0)
            return file_buffer.read()
        
        except Exception as e:
            logger.error(f"Error downloading file {file_id}: {str(e)}")
            raise
    
    async def get_reference_materials(self, folder_id: str) -> List[Dict]:
        """
        Get all reference materials from specified folder
        
        Args:
            folder_id: Google Drive folder ID
        
        Returns:
            List of dicts with file content and metadata
        """
        files = await self.list_files_in_folder(folder_id)
        materials = []
        
        for file_info in files:
            try:
                content = await self.download_file(file_info['id'])
                
                # Determine file type from MIME type
                mime_type = file_info['mimeType']
                if 'pdf' in mime_type:
                    file_type = 'pdf'
                elif 'wordprocessing' in mime_type:
                    file_type = 'docx'
                elif 'presentation' in mime_type:
                    file_type = 'pptx'
                else:
                    file_type = 'unknown'
                
                materials.append({
                    "id": file_info['id'],
                    "name": file_info['name'],
                    "content": content,
                    "file_type": file_type,
                    "size": file_info.get('size', 0)
                })
                
                logger.info(f"Downloaded reference: {file_info['name']}")
            
            except Exception as e:
                logger.warning(f"Skipping file {file_info['name']}: {str(e)}")
                continue
        
        return materials
    
    async def get_file_by_name(self, filename: str, folder_id: str) -> Dict:
        """
        Get a specific file by name
        
        Args:
            filename: Name of the file to retrieve
            folder_id: Google Drive folder ID
        
        Returns:
            Dict with file content and metadata
        """
        try:
            query = f"name='{filename}' and '{folder_id}' in parents and trashed=false"
            
            results = self.service.files().list(
                q=query,
                fields="files(id, name, mimeType, size)",
                pageSize=1
            ).execute()
            
            files = results.get('files', [])
            
            if not files:
                raise FileNotFoundError(f"File '{filename}' not found in Google Drive")
            
            file_info = files[0]
            content = await self.download_file(file_info['id'])
            
            return {
                "id": file_info['id'],
                "name": file_info['name'],
                "content": content,
                "file_type": self._get_file_type(file_info['mimeType'])
            }
        
        except Exception as e:
            logger.error(f"Error getting file '{filename}': {str(e)}")
            raise
    
    def _get_file_type(self, mime_type: str) -> str:
        """Extract file type from MIME type"""
        if 'pdf' in mime_type:
            return 'pdf'
        elif 'wordprocessing' in mime_type:
            return 'docx'
        elif 'presentation' in mime_type:
            return 'pptx'
        return 'unknown'


# Global instance
google_drive_client = GoogleDriveClient()