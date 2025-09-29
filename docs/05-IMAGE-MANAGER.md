# 05 - Image Manager

## Cel
Zarządzanie obrazkami opon - pobieranie, cache, miniatury, placeholder.
Optymalizacja storage i CDN.

## Funkcjonalności
- Pobieranie obrazków z platformaopon.pl
- Local cache z hierarchią katalogów
- Generowanie miniatur (150x150, 300x300)
- Placeholder dla brakujących
- Kompresja i optymalizacja

## Implementacja

### backend/app/services/image_manager.py

```python
import httpx
import asyncio
from pathlib import Path
from typing import Optional, Tuple, List
from PIL import Image
import hashlib
import io
from datetime import datetime

class ImageManager:
    """Manage tire images - download, cache, thumbnails"""

    def __init__(self, storage_path: str = "/app/storage/images"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Thumbnail sizes
        self.thumbnail_sizes = [
            (150, 150),  # Small thumbnail
            (300, 300),  # Medium thumbnail
            (600, 600)   # Large thumbnail
        ]
        
        # Placeholder image path
        self.placeholder_path = self.storage_path / "placeholder.jpg"

    async def download_image(self, image_url: str, ean: str) -> Optional[str]:
        """
        Download image from URL and save locally
        
        Args:
            image_url: Source image URL
            ean: Tire EAN for organizing
            
        Returns:
            Local path to saved image
        """
        if not image_url:
            return None

        # Create directory for EAN
        ean_dir = self.storage_path / ean[:3] / ean
        ean_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename from URL hash
        url_hash = hashlib.md5(image_url.encode()).hexdigest()[:8]
        filename = f"{ean}_{url_hash}.jpg"
        file_path = ean_dir / filename

        # Check if already exists
        if file_path.exists():
            return str(file_path)

        try:
            # Download image
            async with httpx.AsyncClient() as client:
                response = await client.get(image_url, timeout=30.0)
                response.raise_for_status()
                
                # Save original
                file_path.write_bytes(response.content)
                
                # Generate thumbnails
                await self._generate_thumbnails(file_path, ean_dir)
                
                return str(file_path)
                
        except Exception as e:
            print(f"Error downloading image: {e}")
            return None

    async def _generate_thumbnails(
        self,
        original_path: Path,
        output_dir: Path
    ) -> List[str]:
        """
        Generate thumbnail versions of image
        
        Args:
            original_path: Path to original image
            output_dir: Directory to save thumbnails
            
        Returns:
            List of thumbnail paths
        """
        thumbnails = []
        
        try:
            # Open original image
            with Image.open(original_path) as img:
                # Convert to RGB if necessary
                if img.mode not in ('RGB', 'RGBA'):
                    img = img.convert('RGB')
                
                # Generate each thumbnail size
                for width, height in self.thumbnail_sizes:
                    # Create thumbnail
                    thumb = img.copy()
                    thumb.thumbnail((width, height), Image.Resampling.LANCZOS)
                    
                    # Save thumbnail
                    thumb_filename = original_path.stem + f"_{width}x{height}.jpg"
                    thumb_path = output_dir / thumb_filename
                    
                    # Save with optimization
                    thumb.save(
                        thumb_path,
                        "JPEG",
                        quality=85,
                        optimize=True,
                        progressive=True
                    )
                    
                    thumbnails.append(str(thumb_path))
                    
        except Exception as e:
            print(f"Error generating thumbnails: {e}")
            
        return thumbnails

    def get_image_path(
        self,
        ean: str,
        size: Optional[Tuple[int, int]] = None
    ) -> str:
        """
        Get image path for EAN, fallback to placeholder
        
        Args:
            ean: Tire EAN
            size: Optional thumbnail size
            
        Returns:
            Path to image or placeholder
        """
        # Build expected path
        ean_dir = self.storage_path / ean[:3] / ean
        
        if not ean_dir.exists():
            return str(self.placeholder_path)
        
        # Find images in directory
        images = list(ean_dir.glob(f"{ean}_*.jpg"))
        
        if not images:
            return str(self.placeholder_path)
        
        # If specific size requested
        if size:
            size_suffix = f"{size[0]}x{size[1]}"
            for img in images:
                if size_suffix in img.name:
                    return str(img)
        
        # Return original (largest) image
        original = [img for img in images if "x" not in img.stem]
        if original:
            return str(original[0])
            
        # Return any available image
        return str(images[0])

    async def optimize_image(self, image_path: str) -> str:
        """
        Optimize image file size
        
        Args:
            image_path: Path to image
            
        Returns:
            Path to optimized image
        """
        path = Path(image_path)
        
        if not path.exists():
            return image_path
        
        try:
            with Image.open(path) as img:
                # Convert to RGB
                if img.mode not in ('RGB', 'RGBA'):
                    img = img.convert('RGB')
                
                # Save with optimization
                optimized_path = path.with_suffix('.optimized.jpg')
                img.save(
                    optimized_path,
                    "JPEG",
                    quality=85,
                    optimize=True,
                    progressive=True
                )
                
                # Replace original if smaller
                if optimized_path.stat().st_size < path.stat().st_size:
                    optimized_path.replace(path)
                else:
                    optimized_path.unlink()
                    
        except Exception as e:
            print(f"Error optimizing image: {e}")
            
        return str(path)

    def cleanup_old_images(self, days: int = 30) -> int:
        """
        Remove images older than specified days
        
        Args:
            days: Age threshold in days
            
        Returns:
            Number of removed files
        """
        removed = 0
        cutoff = datetime.now().timestamp() - (days * 86400)
        
        for img_file in self.storage_path.rglob("*.jpg"):
            if img_file.stat().st_mtime < cutoff:
                try:
                    img_file.unlink()
                    removed += 1
                except Exception as e:
                    print(f"Error removing {img_file}: {e}")
                    
        return removed

    def get_storage_stats(self) -> dict:
        """
        Get storage statistics
        
        Returns:
            Dictionary with storage stats
        """
        total_size = 0
        file_count = 0
        
        for img_file in self.storage_path.rglob("*.jpg"):
            total_size += img_file.stat().st_size
            file_count += 1
            
        return {
            "total_files": file_count,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "average_size_kb": round(total_size / file_count / 1024, 2) if file_count > 0 else 0
        }


class ImageBatchProcessor:
    """Process images in batches"""

    def __init__(self, image_manager: ImageManager, concurrency: int = 5):
        self.image_manager = image_manager
        self.concurrency = concurrency

    async def download_batch(
        self,
        images: List[Tuple[str, str]]
    ) -> List[str]:
        """
        Download multiple images concurrently
        
        Args:
            images: List of (url, ean) tuples
            
        Returns:
            List of local paths
        """
        semaphore = asyncio.Semaphore(self.concurrency)
        
        async def download_with_limit(url: str, ean: str):
            async with semaphore:
                return await self.image_manager.download_image(url, ean)
        
        tasks = [
            download_with_limit(url, ean)
            for url, ean in images
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out errors
        paths = []
        for result in results:
            if isinstance(result, str):
                paths.append(result)
            elif isinstance(result, Exception):
                print(f"Batch download error: {result}")
                
        return paths


class ImageCDN:
    """CDN integration for images"""

    def __init__(self, cdn_base_url: str):
        self.cdn_base_url = cdn_base_url.rstrip('/')

    def get_cdn_url(self, local_path: str) -> str:
        """
        Convert local path to CDN URL
        
        Args:
            local_path: Local file path
            
        Returns:
            CDN URL
        """
        # Extract relative path
        path = Path(local_path)
        relative = path.relative_to("/app/storage/images")
        
        # Build CDN URL
        cdn_url = f"{self.cdn_base_url}/{relative}"
        return cdn_url.replace("\\", "/")  # Fix Windows paths

    def get_responsive_urls(self, ean: str) -> dict:
        """
        Get URLs for all image sizes
        
        Args:
            ean: Tire EAN
            
        Returns:
            Dictionary with size -> URL mapping
        """
        base_path = f"{ean[:3]}/{ean}"
        
        return {
            "original": f"{self.cdn_base_url}/{base_path}/{ean}_*.jpg",
            "small": f"{self.cdn_base_url}/{base_path}/{ean}_*_150x150.jpg",
            "medium": f"{self.cdn_base_url}/{base_path}/{ean}_*_300x300.jpg",
            "large": f"{self.cdn_base_url}/{base_path}/{ean}_*_600x600.jpg"
        }
```

## Storage Structure

```
storage/images/
├── placeholder.jpg
├── 590/           # First 3 digits of EAN
│   └── 5901234567890/
│       ├── 5901234567890_a1b2c3d4.jpg         # Original
│       ├── 5901234567890_a1b2c3d4_150x150.jpg # Thumbnail
│       ├── 5901234567890_a1b2c3d4_300x300.jpg # Thumbnail
│       └── 5901234567890_a1b2c3d4_600x600.jpg # Thumbnail
└── 860/
    └── 8601234567890/
        └── ...
```

## Usage Examples

```python
# Initialize manager
manager = ImageManager("/app/storage/images")

# Download single image
local_path = await manager.download_image(
    "https://platformaopon.pl/images/tire123.jpg",
    "5901234567890"
)

# Get image for display
image_url = manager.get_image_path(
    "5901234567890",
    size=(300, 300)
)

# Batch download
processor = ImageBatchProcessor(manager)
images = [
    ("url1", "ean1"),
    ("url2", "ean2")
]
paths = await processor.download_batch(images)

# CDN integration
cdn = ImageCDN("https://cdn.example.com")
cdn_url = cdn.get_cdn_url(local_path)
```

---
Created by The Collective Borg.tools