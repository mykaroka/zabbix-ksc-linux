import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/kscl'))
import create_monitor as monitor
from kscl import unwrap


class MonitorTests(unittest.TestCase):
    def test_create_only_read_binding(self):
        role = dict(KLHST_ACL_ROLE_ID=77, KLHST_ACL_ROLE_NAME='guid', KLHST_ACL_ROLE_DN=monitor.ROLE)
        existing = dict(account={'kscInternalUserId': 9}, roles=['existing'])
        binding = dict(account={'kscInternalUserId': 41, 'dn': monitor.USER}, roles=['guid'])
        api = Mock(side_effect=[
            {'PxgRetVal': []}, {'strAccessor':'a','PxgRetVal':0}, {},
            {'PxgRetVal':role},
            {'PxgRetVal':dict(role,role_products={'1093':{'1.0.0.0':{'role_perm_allowed':[
                dict(data={k:dict(operation_mask=1,product='1093',version='1.0.0.0')},desc='')
                for k in ('FUNC_AREA_COMMON','FUNC_AREA_GLOPER_SRV')]}}})},
            {'PxgRetVal':'protected'}, {'PxgRetVal':41},
            {'pAclParams':dict(allowed=[],denied=[],roles=[existing])}, {},
            {'pAclParams':dict(allowed=[],denied=[],roles=[existing,binding])}])
        password = monitor.create(api)
        calls = {c.args[0]:c.kwargs for c in api.call_args_list}
        role_data = json.loads(json.dumps(calls['HstAccessControl.AddRole']['pRoleData']),object_hook=unwrap)
        self.assertEqual(role_data['role_products'],{
            '1093':{'1.0.0.0':{'role_perm_allowed':[
                dict(data={k:dict(operation_mask=1,product='1093',version='1.0.0.0')})
                for k in ('FUNC_AREA_COMMON','FUNC_AREA_GLOPER_SRV')]}}})
        self.assertEqual(calls['DataProtectionApi.ProtectUtf16StringGlobally']['szwPlainText'],password)
        self.assertEqual(calls['SecurityPolicy.AddUser']['pUser']['KLSPL_USER_PWD_ENCRYPTED'],
                         {'type':'binary','value':'protected'})
        self.assertEqual(calls['HstAccessControl.ModifyScObjectAcl'],dict(
            nObjType=1,nObjId=-1,bCheckCurrentUserAce=True,pAclParams={'roles':[monitor.pack(binding)]}))

    def test_existing_user(self):
        api = Mock(return_value={'PxgRetVal':[{'KLSPL_USER_NAME':'ZABBIX-MONITOR'}]})
        with self.assertRaisesRegex(RuntimeError,'already exists'):
            monitor.create(api)
        self.assertEqual(api.call_count,1)

    def test_existing_role(self):
        api = Mock(side_effect=[{'PxgRetVal':[]},{'strAccessor':'a','PxgRetVal':1},
                               {'pChunk':{'KLCSP_ITERATOR_ARRAY':[{'KLHST_ACL_ROLE_DN':monitor.ROLE}]}},{}])
        with self.assertRaisesRegex(RuntimeError,'Role already exists'):
            monitor.create(api)
        api.assert_called_with('ChunkAccessor.Release',strAccessor='a')

    def test_read_only_verification(self):
        for extra in (0,2,4,1024):
            def api(method,**params):
                self.assertEqual(method,'HstAccessControl.GetAccessibleFuncAreas')
                return {'pFuncAreasArray':['1093|1.0.0.0|'+k for k in monitor.AREAS]
                        if params['dwAccessMask'] in (1,extra) else []}
            if extra:
                with self.assertRaises(RuntimeError):
                    monitor.verify_access(api)
            else:
                monitor.verify_access(api)
