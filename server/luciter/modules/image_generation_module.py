import base64
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus, urlparse

import requests

from ..config import Settings
from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule


class ImageGenerationModule(BaseAssistantModule):
    FALLBACK_IMAGE_WIDTH = 1024
    FALLBACK_IMAGE_HEIGHT = 1024

    def __init__(self, llm, settings: Settings):
        super().__init__(llm)
        self.image_api_url = settings.image_api_url
        self.image_api_key = settings.image_api_key

    def handle(self, context: AssistantContext) -> ModuleResult:
        prompt = (context.metadata.get("image_prompt") or "").strip() or self._extract_prompt(
            context.message
        )
        if not prompt:
            return ModuleResult(
                intent="image_generation",
                text="Please provide an image prompt so I can generate an image.",
                metadata={"module": "image_generation"},
            )

        image_url, provider, error = self._generate_image(prompt)
        if error:
            return ModuleResult(
                intent="image_generation",
                text=f"I could not generate an image right now: {error}",
                metadata={"module": "image_generation", "error": error},
            )

        return ModuleResult(
            intent="image_generation",
            text=f"Here is your generated image for: {prompt}",
            image_url=image_url,
            metadata={
                "module": "image_generation",
                "image_prompt": prompt,
                "image_provider": provider,
            },
        )

    def _generate_image(self, prompt: str) -> Tuple[Optional[str], str, Optional[str]]:
        custom_error: Optional[str] = None
        if self.image_api_url:
            custom_url, custom_error = self._call_custom_image_api(prompt)
            if custom_url:
                return custom_url, "custom_api", None

        fallback_candidates = [
            ("pollinations", self._build_pollinations_url(prompt)),
            ("loremflickr", self._build_loremflickr_url(prompt)),
            ("picsum", self._build_picsum_url(prompt)),
        ]
        failures: List[str] = []
        if custom_error:
            failures.append(f"custom_api: {custom_error}")
        for provider, url in fallback_candidates:
            image_data_uri, error = self._fetch_image_data_uri(url)
            if image_data_uri:
                return image_data_uri, provider, None
            if error:
                failures.append(f"{provider}: {error}")

        reason = (
            "; ".join(failures)
            if failures
            else "No image provider could return a valid image."
        )
        return None, "fallback", reason

    def _call_custom_image_api(self, prompt: str) -> Tuple[Optional[str], Optional[str]]:
        headers = {"Content-Type": "application/json"}
        if self.image_api_key:
            headers["Authorization"] = f"Bearer {self.image_api_key}"
        if self._is_huggingface_url(self.image_api_url):
            headers["Accept"] = "image/png"

        payload = self._build_custom_payload(prompt)
        try:
            response = requests.post(
                self.image_api_url,
                json=payload,
                headers=headers,
                timeout=45,
            )
        except requests.RequestException as exc:
            return None, str(exc)

        if response.status_code >= 400:
            return None, self._extract_response_error(response)

        content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if content_type.startswith("image/"):
            if not response.content:
                return None, "Image API returned an empty image payload."
            encoded = base64.b64encode(response.content).decode("ascii")
            return f"data:{content_type};base64,{encoded}", None

        data: Any = None
        try:
            data = response.json()
        except ValueError:
            text_value = (response.text or "").strip()
            normalized = self._normalize_url_like_value(text_value)
            if not normalized:
                return None, "Image API returned unsupported non-image content."
            if normalized.startswith("http://") or normalized.startswith("https://"):
                data_uri, _ = self._fetch_image_data_uri(
                    normalized,
                    headers=self._build_auth_headers_for_url(normalized),
                )
                if data_uri:
                    return data_uri, None
            return normalized, None

        url = self._extract_url(data)
        if not url:
            return None, "Image API response did not include an image result."
        if url.startswith("http://") or url.startswith("https://"):
            data_uri, _ = self._fetch_image_data_uri(
                url,
                headers=self._build_auth_headers_for_url(url),
            )
            if data_uri:
                return data_uri, None
        return url, None

    def _build_custom_payload(self, prompt: str) -> Dict[str, Any]:
        if self._is_huggingface_url(self.image_api_url):
            return {"inputs": prompt}
        return {"prompt": prompt}

    @staticmethod
    def _is_huggingface_url(url: str) -> bool:
        try:
            host = (urlparse(url).hostname or "").lower()
        except Exception:
            return False
        return "huggingface.co" in host

    def _build_auth_headers_for_url(self, url: str) -> Optional[Dict[str, str]]:
        if not self.image_api_key:
            return None
        if self._is_huggingface_url(url):
            return {"Authorization": f"Bearer {self.image_api_key}"}
        return None

    def _extract_response_error(self, response: requests.Response) -> str:
        detail = ""
        try:
            payload = response.json()
            if isinstance(payload, dict):
                for key in ("error", "message", "detail"):
                    value = payload.get(key)
                    if isinstance(value, str) and value.strip():
                        detail = value.strip()
                        break
                if not detail:
                    detail = self._clean_excerpt(str(payload))
            elif isinstance(payload, str):
                detail = self._clean_excerpt(payload)
        except ValueError:
            detail = self._clean_excerpt(response.text)

        if detail:
            return f"HTTP {response.status_code}: {detail}"
        return f"HTTP {response.status_code} from image API."

    @staticmethod
    def _build_pollinations_url(prompt: str) -> str:
        safe_prompt = quote_plus(prompt)
        return (
            f"https://image.pollinations.ai/prompt/{safe_prompt}"
            f"?model=flux&nologo=true&width={ImageGenerationModule.FALLBACK_IMAGE_WIDTH}"
            f"&height={ImageGenerationModule.FALLBACK_IMAGE_HEIGHT}"
        )

    def _build_loremflickr_url(self, prompt: str) -> str:
        keywords = self._extract_keywords(prompt)
        keyword_segment = ",".join(keywords)
        return (
            f"https://loremflickr.com/{self.FALLBACK_IMAGE_WIDTH}/{self.FALLBACK_IMAGE_HEIGHT}"
            f"/{keyword_segment}"
        )

    def _build_picsum_url(self, prompt: str) -> str:
        seed = hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:16]
        return f"https://picsum.photos/seed/{seed}/{self.FALLBACK_IMAGE_WIDTH}/{self.FALLBACK_IMAGE_HEIGHT}"

    @staticmethod
    def _extract_keywords(prompt: str) -> List[str]:
        tokens = re.findall(r"[a-zA-Z0-9]+", (prompt or "").lower())
        keywords = [token for token in tokens if len(token) >= 3][:3]
        return keywords or ["art"]

    def _fetch_image_data_uri(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[Optional[str], Optional[str]]:
        try:
            response = requests.get(url, timeout=45, headers=headers)
            response.raise_for_status()
        except requests.RequestException as exc:
            return None, str(exc)

        content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if not content_type.startswith("image/"):
            excerpt = self._clean_excerpt(response.text)
            return None, (
                f"Expected image response but got '{content_type or 'unknown'}'"
                + (f" ({excerpt})" if excerpt else "")
            )
        if not response.content:
            return None, "Provider returned an empty image payload."

        encoded = base64.b64encode(response.content).decode("ascii")
        return f"data:{content_type};base64,{encoded}", None

    @staticmethod
    def _clean_excerpt(value: str) -> str:
        if not value:
            return ""
        collapsed = " ".join(value.split())
        if len(collapsed) <= 120:
            return collapsed
        return f"{collapsed[:117]}..."

    def _extract_prompt(self, text: str) -> str:
        stripped = text.strip()
        lowered = stripped.lower()
        prefixes = [
            "generate an image of",
            "generate image of",
            "create an image of",
            "create image of",
            "draw",
            "image of",
            "make a poster of",
        ]
        for prefix in prefixes:
            if lowered.startswith(prefix):
                return stripped[len(prefix) :].strip() or stripped
        return stripped

    def _extract_url(self, payload: Any) -> Optional[str]:
        if isinstance(payload, str):
            direct_url = self._normalize_url_like_value(payload)
            if direct_url:
                return direct_url
            return self._base64_to_data_uri(payload, default_mime="image/png")
        if isinstance(payload, dict):
            mime_type = self._extract_image_mime_type(payload)
            for key in ("image_url", "url"):
                value = payload.get(key)
                if isinstance(value, str):
                    normalized = self._normalize_url_like_value(value)
                    if normalized:
                        return normalized
            for key in ("b64_json", "image_base64", "base64"):
                value = payload.get(key)
                if isinstance(value, str):
                    data_uri = self._base64_to_data_uri(value, default_mime=mime_type)
                    if data_uri:
                        return data_uri
            data = payload.get("data")
            if isinstance(data, list) and data:
                return self._extract_url(data[0])
            if isinstance(data, dict):
                return self._extract_url(data)
            output = payload.get("output")
            if isinstance(output, list) and output:
                return self._extract_url(output[0])
            if isinstance(output, dict):
                return self._extract_url(output)
            images = payload.get("images")
            if isinstance(images, list) and images:
                return self._extract_url(images[0])
        if isinstance(payload, list) and payload:
            return self._extract_url(payload[0])
        return None

    @staticmethod
    def _normalize_url_like_value(value: str) -> Optional[str]:
        stripped = (value or "").strip()
        if stripped.startswith("http://") or stripped.startswith("https://"):
            return stripped
        if stripped.startswith("data:image/"):
            return stripped
        return None

    @staticmethod
    def _extract_image_mime_type(payload: Dict[str, Any]) -> str:
        for key in ("mime_type", "content_type", "image_mime_type"):
            raw = payload.get(key)
            if isinstance(raw, str):
                cleaned = raw.strip().lower()
                if cleaned.startswith("image/"):
                    return cleaned
        return "image/png"

    @staticmethod
    def _base64_to_data_uri(value: str, default_mime: str = "image/png") -> Optional[str]:
        stripped = (value or "").strip()
        if not stripped:
            return None
        if stripped.startswith("data:image/"):
            return stripped

        cleaned = "".join(stripped.split())
        try:
            base64.b64decode(cleaned, validate=True)
        except Exception:
            return None
        return f"data:{default_mime};base64,{cleaned}"
