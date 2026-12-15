from socrata.authorization import Authorization
from socrata import Socrata
import _commons
import requests

auth = Authorization( 
 "jordan-scgc.demo.socrata.com",
  _commons.USERNAME,
  _commons.PASSWORD
)

client = Socrata(auth)
"nfmf-rgnm"
"3z6c-v856"
'MOCK_DATA_25.csv'
with open('MyTestFile_v2.csv', 'rb') as f:
  view = client.views.lookup("p5ym-y3tq")
  revision = view.revisions.create_update_revision(permission="site",metadata={
        'name': 'Socrata-py bid a thing',
        'description': 'some other stuff',
        "metadata": {
            "custom_fields": {
                "Test": {
                    "Test Metadata": "Test"
                },
                "Common Core": {
                    "Publisher": "Me",
                    "Contact Email": "Me but again"
                }
            }
        },
        "privateMetadata": {
            "custom_fields": {
                "Test Private": {
                    "Can you see me?": "Yes"
                }
            }
        }
    })
  upload = revision.create_upload('My Socrata-py Upload')
  #revision = revision.update(body={
  #  'metadata': {
  #      'name': 'Socrata-py bid a thing',
  #      'description': 'some other stuff',
  #      "metadata": {
  #          "custom_fields": {
  #              "Test": {
  #                  "Test Metadata": "Test"
  #              },
  #              "Common Core": {
  #                  "Publisher": "Me",
  #                  "Contact Email": "Me but again"
  #              }
  #          }
  #      },
  #      "privateMetadata": {
  #          "custom_fields": {
  #              "Test Private": {
  #                  "Can you see me?": "Yes"
  #              }
  #          }
  #      }
  #  }
  #})
  source = upload.csv(f)
  input_schema = source.get_latest_input_schema()
  output = input_schema.get_latest_output_schema()
  output = output.wait_for_finish()
  #job = revision.apply()
  #job = job.wait_for_finish() 