import asyncio
import sys
import os
import zipfile
import re
from playwright.async_api import async_playwright
import datetime

async def generate_image(browser, title_text, content_text, output_filename):
    """
    Generates a single promotional image from the template.
    """
    page = await browser.new_page()

    template_path = os.path.abspath('template.html')
    await page.goto(f'file://{template_path}')

    await page.set_viewport_size({"width": 1080, "height": 1920})

    # Use page.evaluate with arguments to safely set text content
    await page.evaluate('''(args) => {
        document.getElementById("title").textContent = args.title;
        document.getElementById("content").innerHTML = args.content;
    }''', {'title': title_text, 'content': content_text})

    container = await page.query_selector('.container')
    if not container:
        await page.close()
        raise Exception("Could not find the '.container' element in the template.")

    # Get the bounding box of the container
    box = await container.bounding_box()
    if not box:
        await page.close()
        raise Exception("Could not get the bounding box of the '.container' element.")

    # Take a screenshot of the page, clipped to the container's dimensions
    await page.screenshot(path=output_filename, clip=box)
    
    print(f"Successfully generated: {output_filename}")

    await page.close()

async def main():
    # Check for Playwright and provide installation instructions
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("Error: Playwright library not found.")
        print("Please install it by running: pip install playwright")
        print("And install browser binaries: playwright install")
        sys.exit(1)

    # Expect at least one argument: the input file path(s)
    if len(sys.argv) < 2:
        print("Usage: python promo_auto_generator.py <input_text_file_1> [<input_text_file_2> ...]")
        sys.exit(1)

    input_files = sys.argv[1:]
    generated_files = []
    output_dir = "generated_images"
    os.makedirs(output_dir, exist_ok=True)

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()

        for input_file in input_files:
            if not os.path.exists(input_file):
                print(f"Warning: Input file not found at '{input_file}', skipping.")
                continue
            
            print(f"--- Processing file: {input_file} ---")

            # Read and process the file
            with open(input_file, 'r', encoding='utf-8') as f:
                content = f.read()

            lines = content.splitlines()
            main_title = lines[0].strip() if lines else ""
            
            pages_content = []
            # Check if manual separators exist
            if '---' in content:
                print("Found '---' separators, using manual pagination.")
                full_content = "\n".join(lines[1:])
                pages_content = [p.strip() for p in full_content.split('---') if p.strip()]
            else:
                print("No '---' separators found, using automatic segmentation.")
                full_content = "\n".join(lines[1:]).strip()
                
                def split_text(text, max_len=300):
                    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
                    
                    pages = []
                    current_normal_content = ""

                    for para in paragraphs:
                        is_special = ':' in para or '：' in para

                        if is_special:
                            if current_normal_content:
                                pages.append(current_normal_content.strip())
                                current_normal_content = ""
                            
                            if len(para) > max_len:
                                temp_para = para
                                while len(temp_para) > 0:
                                    split_pos = -1
                                    if len(temp_para) > max_len:
                                        try:
                                            split_pos = temp_para.rindex('。', 0, max_len) + 1
                                        except ValueError:
                                            split_pos = max_len
                                    else:
                                        split_pos = len(temp_para)

                                    pages.append(temp_para[:split_pos].strip())
                                    temp_para = temp_para[split_pos:]
                            else:
                                pages.append(para)
                        else: # Normal paragraph
                            if not current_normal_content:
                                current_normal_content = para
                            elif len(current_normal_content) + len(para) + 2 < max_len: # +2 for \n\n
                                current_normal_content += "\n\n" + para
                            else:
                                pages.append(current_normal_content.strip())
                                current_normal_content = para
                    
                    if current_normal_content:
                        pages.append(current_normal_content.strip())
                        
                    return [p for p in pages if p]

                pages_content = split_text(full_content)

            print(f"Found title: '{main_title}'")
            print(f"Found {len(pages_content)} pages of content to generate.")

            def format_text_for_html(text):
                # Split by Chinese sentences, keeping delimiters.
                sentences = re.split(r'(?<=。)\s*', text)
                processed_sentences = []
                for sentence in sentences:
                    if (':' in sentence or '：' in sentence) and sentence.strip():
                        # Split at the colon
                        parts = re.split(r'(:|：)', sentence, maxsplit=1)
                        if len(parts) == 3:
                            # parts[0] is before colon, parts[1] is the colon, parts[2] is after
                            processed_sentences.append(f'<br><b>{parts[0].strip()}{parts[1]}</b>{parts[2].strip()}')
                        else:
                            # If split fails, just append the sentence
                            processed_sentences.append(sentence.strip())
                    elif sentence.strip():
                        processed_sentences.append(sentence.strip())
                
                result = ' '.join(processed_sentences).strip()
                if result.startswith('<br>'):
                    result = result[4:]
                return result

            for i, page_content in enumerate(pages_content):
                safe_filename = "".join(x for x in main_title if x.isalnum() or x in " _-").strip()
                if not safe_filename:
                    # Use the input file name if title is not available
                    safe_filename = os.path.splitext(os.path.basename(input_file))[0]

                output_path = os.path.join(output_dir, f"{safe_filename}_{i+1}.png")
                
                try:
                    formatted_content = format_text_for_html(page_content)
                    await generate_image(browser, main_title, formatted_content, output_path)
                    generated_files.append(output_path)
                except Exception as e:
                    print(f"Error generating image for page {i+1} from {input_file}: {e}")
        
        await browser.close()

    # Package files into a zip
    if generated_files:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_filename = f"promo_images_{timestamp}.zip"
        with zipfile.ZipFile(zip_filename, 'w') as zipf:
            for file in generated_files:
                zipf.write(file, os.path.basename(file))
        print(f"\nAll {len(generated_files)} images have been packaged into: {zip_filename}")
    else:
        print("\nNo images were generated.")

if __name__ == "__main__":
    asyncio.run(main())
