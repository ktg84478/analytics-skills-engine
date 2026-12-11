import pandas as pd
import pytest
from engine import mcp_tools
from engine.source import SourceError


def test_discovery():
    assert len(mcp_tools.discover_skills()['skills']) == 6
    assert mcp_tools.get_skill('reach')['name'] == 'reach'
    assert mcp_tools.get_skill('reach-contribution')['name'] == 'reach-contribution'
    with pytest.raises(ValueError, match='Unknown skill'):
        mcp_tools.get_skill('incrementality')
    with pytest.raises(ValueError, match='Unknown skill'):
        mcp_tools.get_skill('bad')


def test_inspect_and_run(monkeypatch):
    df = pd.DataFrame({'hhid': ['001', '002'], 'channel': ['CTV', 'OLV']})
    meta = {'rows': 2, 'files': 1}
    monkeypatch.setattr(mcp_tools, 'load_gcs', lambda _: (df, meta))
    monkeypatch.setattr('engine.service.load_gcs', lambda _: (df, meta))
    path = 'gs://test/data/a.csv'
    profile = mcp_tools.inspect_dataset(path)
    assert profile['columns'][0]['name'] == 'hhid'
    assert '001' not in str(profile)
    assert mcp_tools.execute_skill(path, 'reach')['results']['reach']['metrics']['total_reach'] == 2
    assert mcp_tools.analyze_dataset(path)['results']['pacing']['status'] == 'skipped'
    assert mcp_tools.execute_skill(path, 'reach-contribution')['results']['reach-contribution']['metrics']['allocated_reach'] == 2
    with pytest.raises(ValueError, match='Unknown skill'):
        mcp_tools.execute_skill(path, 'incrementality')


def test_invalid_path(monkeypatch):
    def reject(_):
        raise SourceError('outside allowlist')
    monkeypatch.setattr(mcp_tools, 'load_gcs', reject)
    monkeypatch.setattr('engine.service.load_gcs', reject)
    with pytest.raises(ValueError, match='outside allowlist'):
        mcp_tools.inspect_dataset('gs://bad/secret.csv')
    with pytest.raises(ValueError, match='outside allowlist'):
        mcp_tools.execute_skill('gs://bad/secret.csv')


def test_mcp_transport(monkeypatch):
    pytest.importorskip('mcp')
    import asyncio
    from mcp.shared.memory import create_connected_server_and_client_session
    from engine.mcp_server import mcp
    df = pd.DataFrame({'hhid': ['001', '002'], 'channel': ['CTV', 'OLV']})
    monkeypatch.setattr('engine.service.load_gcs', lambda _: (df, {'rows': 2}))
    async def check():
        async with create_connected_server_and_client_session(mcp._mcp_server) as session:
            tools = await session.list_tools()
            assert {t.name for t in tools.tools} == {'discover_skills', 'get_skill', 'inspect_dataset', 'execute_skill', 'analyze_dataset'}
            result = await session.call_tool('execute_skill', {'gcs_path': 'gs://test/data/a.csv', 'skill': 'reach'})
            assert not result.isError
    asyncio.run(check())
