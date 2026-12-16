import asyncio
import httpx
import json
import time
from pathlib import Path
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
  model_config = SettingsConfigDict(env_file=".env", extra="ignore")

  github_token: str = ""
  max_concurrency: int = Field(default=2, ge=1, le=10)
  max_retries: int = Field(default=3, ge=1, le=5)

class RepoInfo(BaseModel):
  name:str
  stars:int = Field(ge=0)
  language: str

class DeveloperReport(BaseModel):
  username: str
  status: str
  public_repos: int = 0
  followers: int = 0
  top_repos: list[RepoInfo] = []
  error: str | None = None

async def fetch_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    max_retries: int,
    params: dict | None = None,
) -> dict | list:
  for attempt in range(1, max_retries + 1):
    response = await client.get(url, params=params, timeout=5.0)

    if response.status_code in {429,500,502,503,504} and attempt < max_retries:
      await asyncio.sleep(1)
      continue
    response.raise_for_status()
    return response.json()
  raise RuntimeError("Max retries exceeded")

async def analyze_developer(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    username: str,
    max_retries: int,
) -> DeveloperReport:
  user_url = f"https://api.github.com/users/{username}"
  repos_url = f"https://api.github.com/users/{username}/repos"

  async with semaphore:
    try:
      profile_data, repos_data = await asyncio.gather(
        fetch_json_with_retry(client, user_url, max_retries),
        fetch_json_with_retry(client, repos_url, max_retries, {"sort": "updated", "per_page": 3}),
      )

      top_repos = [
            RepoInfo(
                    name=repo["name"],
                    stars=repo["stargazers_count"],
                    language=repo["language"] or "Unknown",
                )
                for repo in repos_data
            ]
      
      print(f"[OK] Analyzed {username} ({len(top_repos)} top repos)")
      return DeveloperReport(
                username=username,
                status="success",
                public_repos=profile_data["public_repos"],
                followers=profile_data["followers"],
                top_repos=top_repos,
        )
    except Exception as err:
      print(f"[FAILED] {username}: {err}")
      return DeveloperReport(username=username, status="failed", error=str(err))
    
async def main() -> None:
    config = Settings()
    semaphore = asyncio.Semaphore(config.max_concurrency)

    usernames = [
    "torvalds",
    "octocat",
    "gvanrossum",
    "karpathy",
    "this_user_does_not_exist_999",
    ]

    headers = {"Accept": "application/vnd.github+json"}
    if config.github_token:
      headers["Authorization"] = f"Bearer {config.github_token}"

    start_time = time.perf_counter()

    async with httpx.AsyncClient(headers=headers) as client:
      tasks = [analyze_developer(client, semaphore, user, config.max_retries) for user in usernames]

      reports: list[DeveloperReport] = await asyncio.gather(*tasks)

      elapsed = round(time.perf_counter() - start_time, 2)
      succeeded = sum(1 for r in reports if r.status == "success")
      print(f"\nDone! {succeeded}/{len(usernames)} succeeded in {elapsed}s")

    export_data = [r.model_dump() for r in reports ]

    Path("developer_report.json").write_text(json.dumps(export_data, indent=2))
    print("Saved full report to developer_report.json")

if __name__ == "__main__":
   asyncio.run(main())