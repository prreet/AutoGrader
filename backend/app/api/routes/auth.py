"""
Authentication Routes
Handles Azure MSAL and Google Drive authentication
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from app.services.auth.azure_msal import azure_client
from app.services.auth.google_drive import google_drive_client
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class AuthResponse(BaseModel):
    status: str
    message: str
    auth_url: str | None = None


# ==================== Azure MSAL Routes ====================

@router.get("/azure/login", response_model=AuthResponse)
async def azure_login():
    """
    Get Azure OAuth login URL
    User should be redirected to this URL to authenticate
    """
    try:
        auth_url = azure_client.get_auth_url()
        return AuthResponse(
            status="success",
            message="Redirect user to auth_url for authentication",
            auth_url=auth_url
        )
    except Exception as e:
        logger.error(f"Azure login error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/callback")
async def azure_callback(code: str = Query(..., description="Authorization code")):
    """
    Azure OAuth callback endpoint
    Exchanges authorization code for access token
    """
    try:
        result = await azure_client.acquire_token_by_code(code)
        
        if result["status"] == "success":
            # Return HTML to close the popup and notify parent window
            return HTMLResponse(content="""
                <html>
                <head><title>Authentication Success</title></head>
                <body>
                    <h2>✓ Authentication Successful!</h2>
                    <p>You can close this window and return to the application.</p>
                    <script>
                        // Notify parent window and close popup
                        if (window.opener) {
                            window.opener.postMessage({type: 'auth_success'}, '*');
                            setTimeout(() => window.close(), 1000);
                        }
                    </script>
                </body>
                </html>
            """)
        else:
            return HTMLResponse(content=f"""
                <html>
                <head><title>Authentication Failed</title></head>
                <body>
                    <h2>✗ Authentication Failed</h2>
                    <p>Error: {result['message']}</p>
                    <p>Please close this window and try again.</p>
                </body>
                </html>
            """, status_code=400)
    
    except Exception as e:
        logger.error(f"Azure callback error: {str(e)}")
        return HTMLResponse(content=f"""
            <html>
            <head><title>Authentication Error</title></head>
            <body>
                <h2>✗ Authentication Error</h2>
                <p>Error: {str(e)}</p>
                <p>Please close this window and try again.</p>
            </body>
            </html>
        """, status_code=500)


@router.get("/azure/status")
async def azure_status():
    """Check Azure authentication status"""
    has_token = azure_client.access_token is not None
    accounts = azure_client.msal_app.get_accounts()
    
    return {
        "authenticated": has_token,
        "has_token": has_token,
        "token_length": len(azure_client.access_token) if azure_client.access_token else 0,
        "accounts_count": len(accounts),
        "account_usernames": [acc.get("username", "unknown") for acc in accounts] if accounts else []
    }


@router.post("/azure/refresh")
async def azure_refresh():
    """Refresh Azure access token"""
    try:
        success = await azure_client.refresh_token()
        if success:
            return {
                "status": "success",
                "message": "Token refreshed successfully"
            }
        else:
            raise HTTPException(
                status_code=401,
                detail="Failed to refresh token"
            )
    
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Google Drive Routes ====================

@router.get("/google/status")
async def google_status():
    """Check Google Drive service status"""
    try:
        # Just check if the service is initialized
        # Don't try to list files without a folder ID
        if google_drive_client.service is None:
            return {
                "authenticated": False,
                "status": "error",
                "message": "Google Drive service not initialized"
            }
        
        return {
            "authenticated": True,
            "status": "connected",
            "message": "Google Drive service ready"
        }
    except Exception as e:
        logger.error(f"Google status check error: {str(e)}")
        return {
            "authenticated": False,
            "status": "error",
            "message": str(e)
        }


@router.get("/azure/folders")
async def list_onedrive_folders():
    """List available folders in OneDrive root"""
    try:
        if not azure_client.access_token:
            # Try to refresh from cache
            await azure_client.refresh_token()
            
            if not azure_client.access_token:
                raise HTTPException(
                    status_code=401, 
                    detail="Not authenticated. Please log in to OneDrive first."
                )
        
        # Get all items in root
        import httpx
        headers = {
            "Authorization": f"Bearer {azure_client.access_token}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{azure_client.graph_endpoint}/me/drive/root/children",
                headers=headers,
                timeout=30.0
            )
            
            # Handle 401 - token might be expired
            if response.status_code == 401:
                logger.info("Token expired, attempting refresh")
                refreshed = await azure_client.refresh_token()
                if refreshed:
                    # Retry with new token
                    headers["Authorization"] = f"Bearer {azure_client.access_token}"
                    response = await client.get(
                        f"{azure_client.graph_endpoint}/me/drive/root/children",
                        headers=headers,
                        timeout=30.0
                    )
                else:
                    raise HTTPException(
                        status_code=401,
                        detail="Authentication expired. Please log in again."
                    )
            
            response.raise_for_status()
            data = response.json()
            
            # Filter for folders only
            folders = [
                {
                    "name": item["name"],
                    "path": item["name"],  # Remove leading slash
                    "id": item["id"]
                }
                for item in data.get("value", [])
                if "folder" in item
            ]
            
            return {
                "folders": folders,
                "total": len(folders)
            }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"List folders error: {str(e)}")
        
        # Parse Graph API error
        error_msg = str(e)
        if "401" in error_msg or "Unauthorized" in error_msg:
            raise HTTPException(
                status_code=401,
                detail="Authentication expired. Please log in again to OneDrive."
            )
        
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/test")
async def test_auth():
    """Test endpoint to verify auth routes are working"""
    return {
        "status": "ok",
        "message": "Auth routes are working"
    }