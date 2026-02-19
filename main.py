from docker_executor import DockerExecutor

if __name__ == "__main__":
    repo_url = input("Enter GitHub repository URL: ").strip()

    executor = DockerExecutor(repo_url)
    executor.execute()

    print("\n✅ Execution complete.")
    print("📁 Check the 'run_state/' directory for results.")
