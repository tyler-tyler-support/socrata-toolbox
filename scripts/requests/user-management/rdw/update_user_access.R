# README
# This script contols the data wrangling steps to update the user access dataset at:
# https://rdw-internal.data.eu.socrata.com/d/8vqr-bvsu
#
# The script loops through the list of users on the domain and creates a dataset showing which individual assets
# those users have access to, either as owners, collaborators, viewers or members of a team with privileges.
#
# The output dataset must be manually replaced on the RDW domain.


library(httr); library(data.table); library(stringr)
setwd("~/Documents/GitHub/CS-ETL/opendata.rdw.nl/User Access Audit/")

auth <- httr::authenticate(Sys.getenv("EU_key"), Sys.getenv("EU_secret"))
domain <- "rdw-internal.data.eu.socrata.com"

# Export the user dataset from the domain at the following link, and read it in as `users`:
# https://rdw-internal.data.eu.socrata.com/admin/users/export.csv

users <- fread("users_rdw.csv")

l <- list()

for(i in 1:nrow(users)){
  user <- users[i]
  team_ids <- strsplit(user$`Team ID(s)`, ";")[[1]]
  team_ids_string <- paste0(paste0("shared_to=", team_ids), collapse="&")
  user_uid <- user$UID
  
  owns <- content(GET(
    str_interp(
      "https://${domain}/api/catalog/v1?domains=${domain}&search_context=${domain}&show_unsupported_data_federated_assets=false&show_visibility=true&for_user=${user_uid}"
    ),
    auth
  ))
  
  shared <- content(GET(
    str_interp(
      "https://${domain}/api/catalog/v1?domains=${domain}&search_context=${domain}&show_unsupported_data_federated_assets=false&show_visibility=true&shared_to=${user_uid}&${team_ids_string}"
    ),
    auth
  ))
  
  results <- rbind(
    rbindlist(lapply(owns$results, function(x){
      data.table(
        name = x$resource$name,
        asset_uid = x$resource$id,
        asset_link = paste0("https://", domain, "/d/", x$resource$id),
        type = x$resource$type,
        owner = TRUE
      )
    }))[, user:=user_uid],
    rbindlist(lapply(shared$results, function(x){
      data.table(
        name = x$resource$name,
        asset_uid = x$resource$id,
        asset_link = paste0("https://", domain, "/d/", x$resource$id),
        type = x$resource$type,
        owner = FALSE
      )
    }))[, user:=user_uid],
    fill = T
  )
  
  if(ncol(results)!=1){
    results <- results[!is.na(name)]
  } else {
    results <- results[1]
  }
  
  l[[i]] <- results
  
  print(i)
  Sys.sleep(.5)
}; rm(i, user, team_ids, team_ids_string, user_uid, shared, owns)


l2 <- rbindlist(l, fill = T)

final <- merge(
  users,
  l2,
  by.x = "UID",
  by.y = "user"
)


# dupe <- final[, .N, by=.(`Email Address`, asset_uid)][N>1][, paste(`Email Address`, asset_uid)]
# final[!paste(`Email Address`, asset_uid) %in% dupe & owner==FALSE]

final2 <- final[`Email Address`!="shpv@rdw.nl"]

final2[, .N, by=.(`Email Address`, asset_uid)][N>1]

# Don't save this to Github, save locally and delete because it has email addresses
fwrite(final2, "~/Downloads/rdw2.csv")












