"""Convert Markdown and PDF files into EPUB books for the XTEink X3 e-reader."""

from .convert import ConversionError, ConversionResult, convert_file, default_css

__all__ = ["ConversionError", "ConversionResult", "convert_file", "default_css"]
__version__ = "0.1.0"
