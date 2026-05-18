import re
import requests
import streamlit as st
from urllib.parse import quote_plus

st.set_page_config(page_title="논문 검색 도우미", page_icon="🔎", layout="wide")

OPENALEX_URL = "https://api.openalex.org/works"

st.title("🔎 논문 검색 도우미")
st.write("문장처럼 입력해도 자동으로 검색어를 보정해서 관련 논문 후보와 원문/PDF 링크를 보여줍니다.")

query = st.text_input(
    "검색어 입력",
    placeholder="예: 디지털 기기 활용 관련해서 통계조사에서 사용된 문항들"
)

limit = st.slider("표시할 논문 수", 5, 30, 10)


def is_doi(text):
    return re.search(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", text, re.I)


def generate_smart_queries(user_input):
    queries = []
    original = user_input.strip()

    if original:
        queries.append(original)

    remove_words = [
        "관련해서", "관련한", "관련", "찾아줘", "알려줘",
        "사용된", "사용한", "쓰인", "문항들", "문항",
        "논문", "사이트", "다운", "다운로드", "통계조사에서",
        "척도 항목", "항목", "질문지", "설문지"
    ]

    cleaned = original
    for w in remove_words:
        cleaned = cleaned.replace(w, "")

    cleaned = " ".join(cleaned.split())

    if cleaned and cleaned != original:
        queries.append(cleaned)

    if any(word in original for word in ["디지털", "기기", "스마트폰", "인터넷", "정보화", "ICT"]):
        queries.extend([
            "디지털 기기 활용 척도",
            "디지털 리터러시 척도",
            "스마트폰 활용 능력 척도",
            "정보화 활용 능력 척도",
            "디지털 정보 활용 능력 척도",
            "digital device use questionnaire",
            "digital literacy scale",
            "ICT use questionnaire",
            "technology use survey items",
            "smartphone use scale",
            "internet use questionnaire"
        ])

    if any(word in original for word in ["우울", "depression"]):
        queries.extend([
            "우울 척도",
            "한국판 우울 척도",
            "depression scale",
            "depression questionnaire",
            "CES-D scale",
            "Geriatric Depression Scale"
        ])

    if any(word in original for word in ["외로움", "고독", "loneliness"]):
        queries.extend([
            "외로움 척도",
            "고독감 척도",
            "loneliness scale",
            "UCLA Loneliness Scale"
        ])

    if any(word in original for word in ["삶의 만족", "생활만족", "life satisfaction"]):
        queries.extend([
            "삶의 만족도 척도",
            "생활만족도 척도",
            "life satisfaction scale",
            "Satisfaction With Life Scale"
        ])

    if any(word in original for word in ["불안", "anxiety"]):
        queries.extend([
            "불안 척도",
            "한국판 불안 척도",
            "anxiety scale",
            "anxiety questionnaire",
            "Beck Anxiety Inventory"
        ])

    unique = []
    for q in queries:
        q = q.strip()
        if q and q not in unique:
            unique.append(q)

    return unique[:12]


def search_papers(q, limit=5):
    params = {
        "search": q,
        "per-page": limit
    }

    try:
        res = requests.get(OPENALEX_URL, params=params, timeout=15)
        res.raise_for_status()
        data = res.json().get("results", [])

        papers = []

        for item in data:
            title = item.get("title") or "제목 없음"
            year = item.get("publication_year") or "연도 미상"

            venue = "출처 미상"
            primary_location = item.get("primary_location")
            if primary_location:
                source = primary_location.get("source")
                if source:
                    venue = source.get("display_name") or "출처 미상"

            doi = item.get("doi")
            if doi:
                doi = doi.replace("https://doi.org/", "")

            authors = []
            for a in item.get("authorships", [])[:5]:
                author = a.get("author", {})
                name = author.get("display_name")
                if name:
                    authors.append({"name": name})

            pdf_url = None
            landing_url = None

            if primary_location:
                pdf_url = primary_location.get("pdf_url")
                landing_url = primary_location.get("landing_page_url")

            if not landing_url:
                landing_url = item.get("id")

            cited = item.get("cited_by_count", 0)

            papers.append({
                "title": title,
                "year": year,
                "venue": venue,
                "authors": authors,
                "url": landing_url,
                "externalIds": {"DOI": doi},
                "citationCount": cited,
                "openAccessPdf": {"url": pdf_url}
            })

        return papers

    except Exception as e:
        st.error(f"'{q}' 검색 중 오류가 발생했습니다: {e}")
        return []


def make_search_links(q):
    encoded = quote_plus(q)
    return {
        "Google Scholar": f"https://scholar.google.com/scholar?q={encoded}",
        "RISS": f"https://www.riss.kr/search/Search.do?query={encoded}",
        "KCI": f"https://www.kci.go.kr/kciportal/po/search/poArtiSearList.kci?searchBean.searchText={encoded}",
        "DBpia": f"https://www.dbpia.co.kr/search/topSearch?searchOption=all&query={encoded}",
        "KISS": f"https://kiss.kstudy.com/Search/Result?field=1&query={encoded}",
        "OpenAlex": f"https://openalex.org/works?page=1&filter=default.search%3A{encoded}",
    }


def render_paper_card(paper):
    title = paper.get("title") or "제목 없음"
    year = paper.get("year") or "연도 미상"
    venue = paper.get("venue") or "출처 미상"
    authors = paper.get("authors") or []
    author_text = ", ".join([a.get("name", "") for a in authors[:3]])

    if len(authors) > 3:
        author_text += " et al."
    if not author_text:
        author_text = "저자 미상"

    doi = paper.get("externalIds", {}).get("DOI")
    paper_url = paper.get("url")
    pdf_url = paper.get("openAccessPdf", {}).get("url")
    citation_count = paper.get("citationCount", 0)

    with st.container(border=True):
        st.markdown(f"### {title}")
        st.write(f"**저자:** {author_text}")
        st.write(f"**연도:** {year} / **출처:** {venue} / **인용 수:** {citation_count}")

        if doi:
            st.write(f"**DOI:** `{doi}`")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            if paper_url:
                st.link_button("논문 페이지", paper_url)

        with col2:
            if doi:
                st.link_button("DOI 열기", f"https://doi.org/{doi}")

        with col3:
            if pdf_url:
                st.link_button("무료 PDF/원문", pdf_url)
            else:
                st.caption("PDF 링크 없음")

        with col4:
            scholar_url = f"https://scholar.google.com/scholar?q={quote_plus(title)}"
            st.link_button("Scholar 재검색", scholar_url)


if st.button("논문 검색하기"):
    if not query.strip():
        st.warning("검색어를 입력해주세요.")
    else:
        st.divider()

        doi_match = is_doi(query)
        if doi_match:
            doi = doi_match.group(0)
            st.success("DOI가 감지되었습니다.")
            st.link_button("DOI 공식 페이지 열기", f"https://doi.org/{doi}")

        smart_queries = generate_smart_queries(query)

        st.subheader("🧠 자동 생성된 검색식")
        for sq in smart_queries:
            st.code(sq)

        st.divider()
        st.subheader("📚 관련 논문 후보")

        all_papers = []

        with st.spinner("여러 검색식으로 논문을 찾는 중입니다..."):
            for sq in smart_queries:
                results = search_papers(sq, limit=5)
                all_papers.extend(results)

        seen = set()
        papers = []

        for paper in all_papers:
            title = paper.get("title") or ""
            doi = paper.get("externalIds", {}).get("DOI") or ""
            key = doi if doi else title.lower()

            if key and key not in seen:
                seen.add(key)
                papers.append(paper)

        papers = papers[:limit]

        if papers:
            for paper in papers:
                render_paper_card(paper)
        else:
            st.warning("API에서 논문 후보를 찾지 못했습니다. 아래 검색 사이트에서 직접 확인해보세요.")

        st.divider()
        st.subheader("🔗 국내/해외 검색 사이트 바로가기")

        links = make_search_links(query)
        cols = st.columns(3)

        for i, (name, url) in enumerate(links.items()):
            with cols[i % 3]:
                st.link_button(name, url)